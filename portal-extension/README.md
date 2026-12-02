# YojanaMitra Portal Assistant

This Chrome/Edge Manifest V3 extension opens a verified Indian government portal and fills matching form fields from a short-lived YojanaMitra application plan.

## Safety boundary

- Works only on HTTPS `*.gov.in` and `*.nic.in` pages.
- Data is held in `chrome.storage.session`, scoped to one portal tab, expires after 30 minutes, and is cleared when that tab closes.
- Existing non-empty fields are never overwritten automatically.
- Aadhaar, OTP, CAPTCHA, passwords, document uploads, e-sign and the final Submit action are always manual.
- Unknown required fields are highlighted and requested from the citizen inside the portal overlay.

## Install locally

1. Open `chrome://extensions` (or `edge://extensions`).
2. Enable **Developer mode**.
3. Choose **Load unpacked**.
4. Select this `portal-extension` folder.
5. Reload `http://localhost:3000`.

Complete the application assistant questions, accept the one-time portal consent, then choose **Open and fill official form**.

For deployment on a non-local YojanaMitra domain, add that exact HTTPS origin to the first content-script `matches` list in `manifest.json`. Do not add broad web origins.
