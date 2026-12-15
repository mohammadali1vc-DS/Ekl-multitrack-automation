# Multi-Shipment Tracking Automation

Takes a big list of tracking IDs, tracks them in batches on the hub-ops portal using a browser bot, downloads each result file, and merges everything into one sorted `MultiTrack.csv`.

## What it does

1. Reads `Tracking_ID.csv` and splits the IDs into batches of 3,000.
2. Opens Chrome (Selenium) and logs in to the portal. You complete 2FA by hand.
3. Goes to **Multiple Shipment Tracking**.
4. For each batch: clears the box, pastes the IDs, clicks **Track**, then **Download**.
5. Checks that each download is a valid size, retries up to 10 times if not, and saves it with a timestamp.
6. Merges all downloaded files and sorts them A to Z by the second column (Column B).

```
Tracking_ID.csv ─► Batch files (3000 each) ─► Portal: Track + Download ─► Tracking Output/batch_*.csv ─► MultiTrack.csv
```

## Requirements

- Windows, with Google Chrome installed
- Python 3.10+
- Network or VPN access to the portal

```bash
pip install pandas selenium
```

Selenium 4.6+ downloads the matching ChromeDriver automatically.

## Folder layout

The script uses `C:\Users\<your-user>\Desktop\My Automation\Multitrack Automation` as its base folder.

```
Multitrack Automation/
├── Tracking_ID.csv        ← you provide this
├── Batch Files/           ← created: Batch_001.csv, Batch_002.csv, ...
├── Tracking Output/       ← created: downloaded files and MultiTrack.csv
└── SeleniumProfile/       ← created: Chrome profile, keeps you logged in
```

### Input file format

`Tracking_ID.csv` needs a column named `tracking_id`:

```csv
tracking_id
CUHP2000036302
CUHP2000003306
```

## Configuration

Settings are at the top of the script:

| Setting | Default | Meaning |
| :--- | :--- | :--- |
| `base_path` | `...\My Automation\Multitrack Automation` | Working folder |
| `BATCH_SIZE` | `3000` | IDs per batch |
| `MIN_FILE_SIZE_KB` | `20` | Downloads smaller than this count as failed |
| `MAX_RETRIES` | `10` | Attempts per batch before skipping it |
| `timeout` | `5` | Seconds to wait for page elements |

### Credentials

Don't put them in the code. Set environment variables instead:

```bash
setx PORTAL_USER "your.email@example.com"
setx PORTAL_PASS "your-password"
```

In the script, use `os.environ["PORTAL_USER"]` and `os.environ["PORTAL_PASS"]`.

## Usage

1. Put `Tracking_ID.csv` in the base folder.
2. **Empty `Batch Files` and `Tracking Output` from any previous run** (see Notes).
3. Run:

   ```bash
   python EKL_Shipment_Tracking.py
   ```

4. When prompted, complete 2FA in the browser and press **Enter**. Because the Chrome profile is saved, you usually only need this the first time.
5. Wait for `🎉 ALL DONE`. The merged file is at `Tracking Output/MultiTrack.csv`.

## Output

| File | Contents |
| :--- | :--- |
| `Batch Files/Batch_001.csv` ... | Input IDs split into batches |
| `Tracking Output/batch_<timestamp>_<name>.csv` | One download per batch |
| `Tracking Output/MultiTrack.csv` | All batches combined, sorted by Column B |

## Troubleshooting

| Problem | Fix |
| :--- | :--- |
| `Navigation failed` | The portal layout changed or the page loaded slowly. Increase `timeout`. |
| `Small or corrupt file deleted` | The download was too small. The script retries automatically. |
| `Failed to download ... after 10 attempts` | The batch is skipped. Rerun with only those IDs. |
| `Download timeout` | The portal is slow. Check the connection and retry. |
| Chrome won't start | Close other Chrome windows using the `SeleniumProfile` folder. |
| Login fields not found | Usually means you are already logged in. The script continues. |

## Notes

- **Stale files get reused.** The script processes every `.csv` in `Batch Files` and merges every `batch_*.csv` in `Tracking Output`. Old files from earlier runs will be included, so clear both folders first.
- A skipped batch is only reported in the console, so check the log for `Failed to download`.
- Add `*.csv`, `SeleniumProfile/`, `Batch Files/` and `Tracking Output/` to `.gitignore`. The profile folder holds login sessions.
- Don't publish the internal portal address in a public repo. Move it to a config value.
