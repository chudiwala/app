# Chudi Wala Store — User Guide 🪬

**A complete bangle store on your computer — no technical skills needed!**

---

## 🚀 How to Start the Store

1. Open the `ChudiWala` folder
2. **Double-click** `run_chudiwala.bat`
3. Wait 5-10 seconds — the browser will open automatically
4. Your store is live at: **http://localhost:3000**
5. Admin panel at: **http://localhost:3000/admin**

> **First-time only:** The script installs required software automatically. It may take 1-2 minutes the very first time.

---

## 🛑 How to Stop the Store

- **Double-click** `stop_chudiwala.bat`
- Or simply restart your computer

---

## ⚙️ How to Change Store Settings

Open the file `config.json` in Notepad and edit any value.
**Restart the store after saving changes.**

| Setting | What It Does |
|---------|-------------|
| `brand_name` | Your store name shown on website |
| `tagline` | Tagline shown in footer |
| `whatsapp_number` | WhatsApp number for orders (include country code, e.g. `919876543210` for India) |
| `upi_id` | Your UPI ID for payments (e.g. `yourname@paytm`) |
| `upi_name` | Name shown on UPI payment screen |
| `admin_password` | Password to log into admin panel |
| `hero_banner_text` | Big heading on home page |
| `hero_banner_subtext` | Subtitle text on home page |
| `free_shipping_above` | Order amount above which free shipping shows |
| `store_address` | Address shown on invoices |
| `store_phone` | Phone shown on invoices |

### Example: Change the hero banner

Open `config.json` and find this line:
```json
"hero_banner_text": "Exclusive Bangle Collection 2026",
```
Change it to:
```json
"hero_banner_text": "Diwali Special Sale - Flat 30% Off!",
```
Save the file and restart the store.

---

## 🛡 How to Change Admin Password

1. Open `config.json` in Notepad
2. Find: `"admin_password": "admin123"`
3. Change `admin123` to your new password
4. Save and restart the store

---

## 📱 How to Change WhatsApp Number

Your WhatsApp number must include the country code (India = 91):

- ✅ Correct: `919876543210` (91 + 10-digit number)
- ❌ Wrong: `+919876543210` (no plus sign)
- ❌ Wrong: `9876543210` (no country code)

---

## 🛒 How to Add or Edit Products (Admin Panel)

1. Open browser → go to **http://localhost:3000/admin**
2. Enter your admin password
3. Click **Products** in the sidebar
4. Click **Add New Product** (top right)
5. Fill in:
   - Product Title
   - Category (Bridal, Kada, Glass, etc.)
   - Price & Original Price (for showing discount)
   - Stock quantity
   - Tick the sizes available (2.2, 2.4, 2.6, 2.8, 2.10)
   - Colors (comma-separated)
   - Upload product images
   - Tick "Show on Website"
6. Click **Save Product**

---

## 📦 How to Process an Order

1. Go to **http://localhost:3000/admin**
2. Click **Orders** in sidebar
3. Click on any order to open it
4. Read the customer's **Special Instructions** (if any ⚠️)
5. Click **Move to: In Packing** to start processing
6. Continue clicking to advance through stages:
   - New Order → In Packing → Rider Assigned → Out for Delivery → Delivered
7. Click **Print Invoice** to print the order

---

## 🖨 How to Print an Invoice

1. Open the order detail page in Admin
2. Click the **Print Invoice / Shipping Label** button
3. Your browser's print dialog will open
4. Select your printer or save as PDF

---

## 💾 How to Backup Your Data

Your entire store data is in **2 locations**:

1. **Database:** `chudiwala.db` — contains all products, orders, customers
2. **Product Images:** `uploads/bangles/` folder — all uploaded photos

**To backup:** Simply copy these 2 items to a USB drive or Google Drive.

**To restore:** Paste them back into the ChudiWala folder.

---

## 🗂 Folder Structure Explained

```
ChudiWala/
├── run_chudiwala.bat     ← Double-click to START
├── stop_chudiwala.bat    ← Double-click to STOP
├── config.json           ← Edit store settings here
├── app.py                ← Main server code (don't edit unless technical)
├── chudiwala.db          ← All data (backup this file!)
├── requirements.txt      ← Software list (don't edit)
├── templates/            ← Website pages (HTML files)
├── static/               ← CSS styles and JavaScript
└── uploads/              ← Product images (backup this folder!)
    └── bangles/
```

---

## 🔧 Troubleshooting

### "Python is not installed"
- Download Python from https://www.python.org/downloads/
- During install, **tick the "Add Python to PATH" checkbox**
- Then try running `run_chudiwala.bat` again

### "Port 3000 is busy"
- Run `stop_chudiwala.bat` first
- Wait 5 seconds, then run `run_chudiwala.bat` again

### "Images not showing on website"
- Make sure the image file is in the `uploads/bangles/` folder
- Use JPG or PNG format images only
- Re-upload the image from Admin → Products → Edit Product

### "Admin panel won't open"
- Make sure the store is running (run `run_chudiwala.bat`)
- Go to: http://localhost:3000/admin/login
- Password is in `config.json` → `admin_password`

### "WhatsApp link not working"
- Check your WhatsApp number in `config.json` → `whatsapp_number`
- Make sure it includes country code (e.g. `919876543210`)

### "UPI QR not showing"
- The QR is auto-generated from your UPI ID in `config.json`
- Check that `upi_id` is correct in config.json
- Restart the store to regenerate the QR

---

## 📞 Need Help?

Contact your developer for any technical issues.

---

*Chudi Wala Store — Made with ❤️ in India* 🇮🇳
