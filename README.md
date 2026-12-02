# AI Motion Studio

A private image-to-video studio with an English interface. Members upload images, write prompts, select duration, aspect ratio, and resolution, then preview or download results from their personal history. Simulation uses original planet clips. Uploaded images and prompts do not change the sample content.

## Try it on ChatGPT Sites

Open the [private studio](https://black-owl-motion-studio.joey-sctnnn.chatgpt.site) with the owner's ChatGPT account. Select a reference still, write a prompt, choose a resolution, and click **Generate simulation**. The hosted studio saves prompts and generation history. It discards uploaded images after validation and returns a sample MP4 matching the selected settings.

Open the [Admin panel](https://black-owl-motion-studio.joey-sctnnn.chatgpt.site/admin/) to save API credentials for Kie.ai or Kling AI. The Kie.ai connection test reports the account's remaining credits. The Worker encrypts each API key before writing it to D1 and reads `STUDIO_ADMIN_EMAIL` and `STUDIO_ENCRYPTION_KEY` from the Sites secret store. The encryption key is a base64-encoded 32-byte value. Video generation runs in simulation mode.

The hosted Worker shares the Django workspace template and static assets. After building the local sample videos, run `python sites/export.py runtime/sites-preview` in the project environment. From the exported directory, run `node build.mjs` to build the Sites Worker. The hosting manifest and database migrations live under `sites/`.

## Start on Windows

Install Python 3.12+ and FFmpeg with the H.264 `libx264` encoder on PATH. Open **Mulai Studio.cmd** in the project folder. The launcher installs dependencies, applies database migrations, builds shared sample MP4s, and opens the studio. Keep the launcher running while using the app.

On first use, choose your own administrator username and password in the setup form. Later, sign in to the [local studio](http://127.0.0.1:8765/) with your username or email. If the browser does not open, open `runtime/buka-studio.html` on the server computer. First-admin setup links last 24 hours and stop working after an account exists. Restart the launcher to refresh the link.

## Use the studio

1. Choose a JPG, PNG, or WebP image up to 10 MB and 25 megapixels. Describe the camera or subject motion. **Save** adds a prompt to your private library.
2. Choose 5, 10, or 15 seconds, landscape or portrait, and 720p or 1080p. The default is 720p. Click **Generate simulation**.
3. Play the result or click **MP4** to download it. Jobs continue with the browser closed. **Generation history** opens earlier results.
4. **Reuse settings** restores the prompt, duration, ratio, and resolution. **Generate again** also preserves the selected resolution. Upload a new image when an earlier thumbnail has expired.
5. In **Admin panel → Users**, add members or administrators. **Edit** updates their email, role, active state, or password. Users change their own passwords in **Account settings**.

Landscape files are 1280 × 720 or 1920 × 1080. Portrait files are 720 × 1280 or 1080 × 1920. Earlier simulations retain their original sample files and display **Original sample** in their details. Reusing them defaults to 720p.

## Stack and storage

Django 5.2 supplies authentication, password hashing, CSRF protection, server sessions, and templates. Plain JavaScript handles uploads and the editor. Waitress runs WSGI. Plus Jakarta Sans is bundled with its OFL license.

| Data | Storage and retention |
| --- | --- |
| Accounts, sessions, prompts, settings, history | SQLite at `runtime/studio.sqlite3`, or the persistent directory set by `STUDIO_DATA` |
| Original images | Validated, used for a thumbnail, and released after the request |
| Private thumbnails | WebP up to 500 × 500 in SQLite, protected by owner checks. One-day default retention, configurable from 1–30 days for new generations |
| Simulation video | Shared clips in `runtime/samples/`, selected by ratio, duration, and resolution. Legacy clips are retained for older records |
| Kling credentials | Fernet-encrypted in SQLite. Production encryption and Django keys come from the host secret store |
| Local configuration | Development keys are generated on first start. The runtime directory, including first-admin links, is private and excluded from Git |

The [migrations](studio/migrations/) define the persistent schema. Generation UUIDs and per-owner request keys prevent duplicate submissions. The worker reconciles persisted timestamps after restart, fails jobs with missing samples, and clears expired thumbnails. Studio reads also synchronize jobs. Metadata remains available after thumbnails expire.

## Manual development

On macOS/Linux, run these commands in the project folder.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python scripts/build_samples.py
python manage.py local_studio
```

In Windows PowerShell, use `.\.venv\Scripts\python.exe` after creating the virtual environment. The local launcher starts the server and worker. Ctrl+C stops them. Run `python manage.py test` for backend regression checks.

## Deploy to a Python host

Use one application instance, a persistent volume supporting SQLite locking, and an HTTPS reverse proxy. Restrict filesystem access to the service account. Proxy requests to Waitress over loopback, overwrite `X-Forwarded-Proto`, and limit uploads to 12 MB. Multiple instances require shared storage and a suitable shared database.

1. Install Python, FFmpeg, and the dependencies. Export values from [.env.example](.env.example) through the host environment. Set `STUDIO_PRODUCTION=1`, your hostname, and the persistent volume path.
2. Generate `DJANGO_SECRET_KEY` with `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`. Generate `STUDIO_ENCRYPTION_KEY` with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`. Store both in the host secret store. Back up the encryption key separately from the database.
3. Back up the database before upgrades. Apply migrations and rebuild samples using the service environment. Run `createsuperuser` only for initial administrator setup.

```sh
python manage.py migrate --noinput
python manage.py collectstatic --noinput
python scripts/build_samples.py --output "$STUDIO_DATA/samples"
python manage.py createsuperuser
python manage.py check --deploy
```

4. Supervise the web process and worker with automatic restart. For a reverse proxy on the same machine, run the following services.

```sh
waitress-serve --listen=127.0.0.1:8765 --trusted-proxy=127.0.0.1 --trusted-proxy-headers=x-forwarded-proto --max-request-body-size=12582912 config.wsgi:application
python manage.py sync_jobs --watch
```

Production enables secure cookies and HTTPS redirects. Run `python manage.py clearsessions` periodically. Use consistent SQLite backups and test restoring the database with the same secret store and persistent volume.

## Kling configuration and Live Mode

In **Admin panel → API configuration**, save your official Kling API key and model identifier. The base URL targets the official host. Leaving the key empty preserves the saved key. **Test connection (free)** checks account access through the backend and stores a connection status. **Remove configuration** clears credentials and the model.

**Live Mode is locked in this release.** The adapter in `studio/providers/kling_tasks.py` prepares submission and lookup by external ID for the documented `kling-3.0` schema, including resolution. Its contract is tested offline. A live release requires account and cost verification, a persistent worker recording provider IDs and results, media expiry handling, and an explicitly approved paid test. Additional models require their own capability verification.

[Kling image-to-video documentation](https://kling.ai/document-api/api/video/3-0-omni/image-to-video) · [Account check documentation](https://kling.ai/document-api/api/assets/account-usage)

## Preview and Git

Development uses [mvp/initial-simulation](https://github.com/heryanjo/BO---Ai-Studio/tree/mvp/initial-simulation). The preview runs locally. Deploying this Django app requires a WSGI host and a persistent volume. The supplied brief and UI reference are in [docs](docs/).
