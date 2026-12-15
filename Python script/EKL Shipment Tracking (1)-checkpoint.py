import pandas as pd
import os
import time
import shutil
from math import ceil
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# === Config ===
import getpass


current_user = getpass.getuser()
base_path = rf"C:\Users\{current_user}\Desktop\My Automation\Multitrack Automation"

csv_path      = os.path.join(base_path, "Tracking_ID.csv")
output_folder = os.path.join(base_path, "Batch Files")
user_data_dir = os.path.join(base_path, "SeleniumProfile")
download_dir  = base_path
output_dir    = os.path.join(base_path, "Tracking Output")
timeout       = 5
BATCH_SIZE    = 3000
MIN_FILE_SIZE_KB = 20
MAX_RETRIES   = 10

# === Step 1: Read and Batch Tracking IDs ===
df = pd.read_csv(csv_path)
tracking_ids = df['tracking_id'].dropna().astype(str).tolist()

os.makedirs(output_folder, exist_ok=True)

total_batches = ceil(len(tracking_ids) / BATCH_SIZE)
for i in range(total_batches):
    start = i * BATCH_SIZE
    end = min(start + BATCH_SIZE, len(tracking_ids))
    batch = tracking_ids[start:end]
    batch_df = pd.DataFrame(batch, columns=["tracking_id"])
    batch_filename = f"Batch_{i+1:03}.csv"
    batch_path = os.path.join(output_folder, batch_filename)
    batch_df.to_csv(batch_path, index=False)
    print(f"✅ Saved {batch_filename} with {len(batch)} IDs")

# === Setup Chrome Driver ===
os.makedirs(output_dir, exist_ok=True)
options = Options()
options.add_argument("--start-maximized")
options.add_argument(f"--user-data-dir={user_data_dir}")
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")
options.add_experimental_option("excludeSwitches", ["enable-automation"])
options.add_experimental_option("useAutomationExtension", False)
prefs = {
    "download.default_directory": download_dir,
    "download.prompt_for_download": False,
    "download.directory_upgrade": True
}
options.add_experimental_option("prefs", prefs)

# driver = webdriver.Chrome(service=Service(chromedriver_path), options=options)
driver = webdriver.Chrome(options=options)
wait = WebDriverWait(driver, timeout)

# === Open and Login ===
driver.get("http://10.24.1.71/hub-ops/tracking/shipments")
time.sleep(3)
try:
    username_input = driver.find_element(By.ID, "username")
    username_input.send_keys("mohammadali1.vc@flipkart.com")
    driver.find_element(By.ID, "password").send_keys("KKptnRF9FWaN#2026")
    driver.find_element(By.ID, "loginSubmit").click()
    input("🔐 Complete 2FA manually, then press Enter to continue...")
except:
    print("✅ Already logged in or login not required.")

# === Navigation ===
try:
    wait.until(EC.element_to_be_clickable((By.XPATH, "//div[contains(text(),'Single Shipment Tracking')]"))).click()
    print("✅ Clicked 'Single Shipment Tracking'")
    wait.until(EC.element_to_be_clickable((By.XPATH, "//div[contains(text(),'Multiple Shipment Tracking')]"))).click()
    print("✅ Clicked 'Multiple Shipment Tracking'")
except Exception as e:
    print("❌ Navigation failed:", e)
    driver.quit()
    raise

# === Helpers ===
def get_input_field():
    container = wait.until(EC.presence_of_element_located(
        (By.CSS_SELECTOR, "div[data-testid='selectComponent-shipmentsToBeTracked']")
    ))
    return container.find_element(By.CSS_SELECTOR, "input[id^='react-select-'][type='text']")

def clear_input_field():
    try:
        clear_button = wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//button[contains(@class, 'jNFxRN') and contains(text(), 'Clear')]")
        ))
        clear_button.click()
        time.sleep(1)
        print("🧹 Cleared input field using Clear button")
    except:
        input_field = get_input_field()
        input_field.send_keys(Keys.CONTROL + "a")
        input_field.send_keys(Keys.DELETE)
        print("🧹 Fallback: Cleared input field using keyboard")
        time.sleep(0.5)

def insert_ids_in_batch(ids):
    try:
        input_field = get_input_field()
        ids_string = ",".join(ids)
        driver.execute_script("arguments[0].focus();", input_field)
        driver.execute_script("arguments[0].value = '';", input_field)
        driver.execute_script("""
            const input = arguments[0];
            const lastValue = input.value;
            input.value = arguments[1];
            const event = new Event('input', { bubbles: true });
            event.simulated = true;
            const tracker = input._valueTracker;
            if (tracker) {
                tracker.setValue(lastValue);
            }
            input.dispatchEvent(event);
        """, input_field, ids_string)
        entered_value = driver.execute_script("return arguments[0].value", input_field)
        print(f"⚠️ Inserted {len(ids)} IDs (actual input count: {len(entered_value.split(','))})")
        return True
    except Exception as e:
        print(f"❌ Error during insertion: {str(e)}")
        return False

def click_track_button():
    try:
        wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//button[contains(text(),'Track')]"))).click()
        print("📥 Clicked 'Track'")
        wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//button[contains(text(),'Download')]")))
        return True
    except Exception as e:
        print(f"❌ Track click failed: {e}")
        return False

def download_and_verify():
    try:
        before = set(os.listdir(download_dir))
        wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//button[contains(text(),'Download')]"))).click()
        print("📁 Clicked 'Download'")
        for _ in range(30):
            after = set(os.listdir(download_dir))
            new_files = list(after - before)
            if new_files:
                file_path = os.path.join(download_dir, new_files[0])
                time.sleep(3)
                if os.path.exists(file_path) and os.path.getsize(file_path) > MIN_FILE_SIZE_KB * 1024:
                    new_name = f"batch_{time.strftime('%Y%m%d_%H%M%S')}_{new_files[0]}"
                    shutil.move(file_path, os.path.join(output_dir, new_name))
                    print(f"✅ Downloaded and saved as {new_name}")
                    return True
                elif os.path.exists(file_path):
                    os.remove(file_path)
                    print("⚠️ Small or corrupt file deleted")
                    return False
            time.sleep(1)
        print("❌ Download timeout")
        return False
    except Exception as e:
        print(f"❌ Download error: {e}")
        return False

# === Process All Batches With Retry ===
batch_files = sorted([f for f in os.listdir(output_folder) if f.endswith(".csv")])
for file in batch_files:
    print(f"\n🚚 Processing {file}")
    df_batch = pd.read_csv(os.path.join(output_folder, file))
    ids = df_batch['tracking_id'].dropna().astype(str).tolist()

    for attempt in range(1, MAX_RETRIES + 1):
        print(f"🔁 Attempt {attempt} for {file}")
        clear_input_field()
        if insert_ids_in_batch(ids) and click_track_button():
            if download_and_verify():
                break  # Success!
        if attempt == MAX_RETRIES:
            print(f"❌ Failed to download {file} after {MAX_RETRIES} attempts. Skipping...")

driver.quit()
print("\n🎉 ALL DONE")

import os
import glob
import pandas as pd

# ✅ Replace with
output_dir = os.path.join(base_path, "Tracking Output")
final_output_path = os.path.join(output_dir, "MultiTrack.csv")

# 2. Grab all downloaded batch files
all_files = glob.glob(os.path.join(output_dir, "batch_*.csv"))

if not all_files:
    print("❌ No batch download files found in the Tracking Output directory.")
else:
    print(f"🔄 Combining {len(all_files)} files...")
    # Concatenate all batches into one large dataframe
    combined_df = pd.concat([pd.read_csv(f) for f in all_files], ignore_index=True)
    
    # 3. Sort by Column B (the second column, index 1) from A to Z
    # Using .columns[1] targets Column B dynamically even if its header text changes
    column_b_name = combined_df.columns[1]
    
    print(f"⏳ Sorting rows from A to Z based on Column: '{column_b_name}'...")
    sorted_df = combined_df.sort_values(by=column_b_name, ascending=True)
    
    # 4. Save the sorted file back to your workspace
    sorted_df.to_csv(final_output_path, index=False)
    
    print(f"🎉 Success! Merged and Sorted. Total records: {len(sorted_df)}")
    print(f"📁 Sorted master file saved at: {final_output_path}")