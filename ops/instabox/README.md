# OpenShorts on instabox

Run this CPU-only stack in the box's project directory:

```sh
bash ops/instabox/start.sh
```

The script creates a private `.env.instabox` if missing, builds the services,
prepares persistent media/model directories, and starts the app. Requires
Docker Compose 2.24.4+ and enough free space for a build. The backend uses
one processing job at a time and a strict `SOURCE_MAX_HEIGHT=720` download
ceiling on all routes and fallbacks. Change that value in
`docker-compose.instabox.yml` to adjust the ceiling. A source with no eligible
format fails instead of silently downloading above the limit.

On your own computer, leave this running (replace BOX with your box name):

```sh
npx --yes instabox@latest port-forward BOX 8080:8080
```

Open http://localhost:8080 and enter a Gemini key in Settings. Keep this
gateway private: it binds to the box's loopback interface and has no password.
The backend and renderer ports are not published.

## YouTube cookies

The image includes the tested yt-dlp nightly, EJS, Deno, and the bgutil token
provider. Cookies and a working network route may still be needed for YouTube.
Upload Netscape-format YouTube cookies privately to
`/data/home/youtube-cookies.txt`, then run:

```sh
python3 ops/instabox/import-youtube-cookies.py
```

The importer validates the file, stores it in `.env.instabox` with mode 600,
recreates the backend, and removes the uploaded copy. The runtime environment
file is excluded from Git and Docker image builds. Never publish its contents.
Recreating the container, rather than restarting it, loads changed settings.

## Updating the cloud checkout

Commit and push the intended source changes from your development checkout.
Then, on the box:

```sh
git pull --ff-only
bash ops/instabox/start.sh
```

Resolve local checkout changes before pulling if Git reports a conflict.
The updater preserves `.env.instabox` and the persistent media/model paths.
`YTDLP_VERSION` in the root Dockerfile pins the tested downloader; bump it
when YouTube changes require an update. New source code requires an image
rebuild because this deployment does not mount the source tree.

## Storage

Videos, uploads, and models live in `/data/openshorts`. Download important clips
and back up that directory before deleting the box. Existing jobs are retained
for seven days; deleting a job removes its local outputs. Source height limits
reduce download size, but long jobs still need space for audio, temporary files,
and rendered clips. Monitor `df -h / /data` before starting long jobs.

On the configured box the 4 GiB swap file was relocated to `/swapfile` on the
root disk, with `/etc/fstab` and the instabox swap marker updated. This freed
4 GiB on `/data` without changing the amount of swap. `/data/swapfile` is a
compatibility symlink. Docker's `/var/lib/containerd` points into
`/data/instabox-containerd`; do not delete that directory to free media space.

## Validation

The downloader update was verified against a previously failing YouTube video:
extraction succeeded with formats up to 1080p, and an 8-second MP4 download
passed FFprobe. This deployment now restricts selected downloads to 720p.

```sh
docker compose -f docker-compose.online.yml -f docker-compose.instabox.yml ps
docker compose -f docker-compose.online.yml -f docker-compose.instabox.yml logs --tail 100 backend renderer
```
