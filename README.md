## Website handbook

### How it works

You change a file on GitHub, GitHub runs `build.py`, and the updated website goes live. The website has no database, server or login.

| Path | Purpose | Do you edit it? |
|---|---|---|
| `config.json` | Brand name and contacts | Yes |
| `inventory/` | One folder per property | Yes, often |
| `templates/` | Page wording and layout | Only to change text |
| `static/` | Colours and animation | Only to restyle |
| `build.py`, `requirements.txt` | Builds the website | No |
| `.github/` | Auto-publishing and update checks | Rarely |

### 1. Before publishing

- In `config.json`, replace the sample phone, WhatsApp number (with country code), email, address and hours.
- Keep the quotes and commas as they are, with no comma after the last entry.
- Keep the sample property for your first test, then delete it.

### 2. Publish on GitHub

1. Create a GitHub account and turn on two-factor authentication.
2. Create a **public** repository named `zy-realtor` and tick **Add a README**.
3. Go to **Settings → Pages → Source** and select **GitHub Actions**.
4. Open your unzipped folder. On a Mac, press **Cmd + Shift + .** to reveal the hidden `.github` folder.
5. In the repository, choose **Add file → Upload files**. Drag in everything **inside** the folder, not the outer folder itself, then commit.
6. Check that `.github/workflows/deploy.yml` exists in the repository. If it doesn't, use **Add file → Create new file**, type that path and paste in the file's contents.
7. Open **Actions** and wait for the green tick. The site is at `https://YOUR-USERNAME.github.io/zy-realtor/`.

### 3. Connect your domain

1. Buy a domain and switch on auto-renew.
2. Verify the domain with GitHub before adding it, to protect against takeover (profile **Settings → Pages → Add a domain**).
3. In the repository, go to **Settings → Pages → Custom domain**, enter it and save. Do this before changing DNS.
4. At your domain provider, remove default parking records and add:

| Type | Host | Value (one record each) |
|---|---|---|
| A | `@` | `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153` |
| AAAA | `@` | `2606:50c0:8000::153`, `2606:50c0:8001::153`, `2606:50c0:8002::153`, `2606:50c0:8003::153` |
| CNAME | `www` | `YOUR-USERNAME.github.io` |

5. DNS changes can take up to 24 hours. Then tick **Enforce HTTPS**.
6. Run **Actions → Publish website → Run workflow** so link previews use your domain.

No `CNAME` file is needed with this publishing method.

### 4. Manage properties

Each property is one folder directly inside `inventory`:

| File | Example |
|---|---|
| `title.txt` | 3 BHK Lakeview Flat |
| `price.txt` | ₹ 1.85 Cr, or ₹ 45,000 / month |
| `listing.txt` | Sale or Rent |
| `furnish.txt` | Furnished, Semi-furnished or Unfurnished |
| `location.txt` | Locality, City |
| `description.txt` | Free text; lines starting with `-` become bullets |
| `status.txt` (optional) | Sold, Rented, Reserved or Hidden |
| Photos | `cover.jpg`, `hall.jpg`, and so on |

Name folders `002-lakeview-flat`, `003-park-house`, and so on. Higher numbers show first.

| Task | Steps |
|---|---|
| Add | Open `inventory` → **Add file → Upload files** → drag in the property folder → commit |
| Edit text or price | Open the file → pencil icon → commit |
| Add photos | Open the property folder → **Upload files** |
| Remove a photo | Open the photo → **⋯ → Delete file** |
| Remove a property | Open its folder → **⋯ → Delete directory** |

**Photos**
- Use JPG, PNG, WEBP, GIF or AVIF, resized to about 2000 px.
- On iPhone, choose **Settings → Camera → Formats → Most Compatible** to avoid HEIC files.
- Remove location data before uploading. On Windows: **Properties → Details → Remove Properties and Personal Information**. On Mac Preview: **Tools → Show Inspector → GPS → Remove Location Info**.

### 5. Change the look or wording

- **Brand name:** `initials` and `word` in `config.json`.
- **Home page text:** `templates/home.html`. Leave anything inside `{{ }}` unchanged.
- **Colours:** the first lines of `static/style.css`.

### 6. Preview on your computer (optional)

Install Python 3.12, open a terminal in the folder and run:

```
Windows:
py -m pip install -r requirements.txt
py build.py
py -m http.server -d _site

Mac or Linux:
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python build.py
python3 -m http.server -d _site
```

Then visit `http://localhost:8000`.

### 7. Security

- Use two-factor authentication on GitHub, your domain provider and your business email.
- Give each helper their own GitHub account, and remove access when they leave.
- Everything in the repository is public, including original photos. Never upload passwords, owner details or documents.
- Turn on the domain transfer lock.
- Fonts load from Google. If EU privacy rules apply to you, consider hosting the fonts yourself.

### 8. Costs, limits and rules

- A public repository gets free hosting. You pay for the domain.
- The published site can be up to 1 GB, with a soft limit of 100 GB of traffic a month.
- Browser uploads are limited to 25 MiB per file and 100 files at once.
- GitHub doesn't allow Pages to be used as free hosting for running an online business or for sites mainly facilitating commercial transactions. A showcase site is a grey area. If you move to another host, use build command `pip install -r requirements.txt && python build.py`, output folder `_site`, and set `SITE_URL` to your web address.
- In the US or Canada, only members may use the REALTOR trademark. In India, show your RERA registration number.

### 9. Maintenance routine

| When | Task |
|---|---|
| After each change | Check for a green tick in **Actions** |
| Weekly | Update sold or rented properties and prices |
| Monthly | Merge Dependabot updates under **Pull requests**, then check the site on a phone |
| Every 3 months | Back up with **Code → Download ZIP** |
| Yearly | Check domain renewal, contacts, access list and legal wording |
| When GitHub announces retirement of `ubuntu-24.04` | Change both `runs-on` lines in `deploy.yml` |

### 10. Undo, restore and hand over

- **Undo a bad change:** open a good run from the last 30 days in **Actions** and choose **Re-run all jobs**. Then fix the bad file, or the next change will publish it again.
- **Undo a bad update:** open the merged pull request and click **Revert**.
- **Restore everything:** upload your backup to a new repository using section 2.
- **Hand over:** privately record the GitHub owner, repository address, domain provider, renewal date, who has access and where recovery codes are kept.

### 11. Troubleshooting

| Problem | Fix |
|---|---|
| Whole site shows 404 | Check Pages source is **GitHub Actions**, then run the workflow |
| Red cross after editing `config.json` | Look for a missing quote or an extra comma |
| Property missing | Folder must be directly inside `inventory`, not start with `_`, and not be marked Hidden |
| Sale or rent is wrong | Correct `listing.txt` |
| Photo missing | Check the format, especially HEIC |
| Change not visible | Wait about 10 minutes, then press Ctrl+F5 (Mac: Cmd+Shift+R) |
| Domain or HTTPS not working | Recheck DNS records and allow 24 hours |

Sources:
- [GitHub Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)
- [Managing a custom domain](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site)
- [Setting up an apex domain](https://help.github.com/articles/setting-up-an-apex-domain)
- [Adding a file to a repository](https://docs.github.com/en/enterprise-server@3.18/repositories/working-with-files/managing-files/adding-a-file-to-a-repository)
