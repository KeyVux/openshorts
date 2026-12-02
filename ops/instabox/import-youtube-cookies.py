from pathlib import Path
import http.cookiejar
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
source = Path(sys.argv[1] if len(sys.argv) > 1 else '/data/home/youtube-cookies.txt')
if not source.is_file():
    raise SystemExit('Upload Netscape cookies privately to /data/home/youtube-cookies.txt first.')
source.chmod(0o600)
jar = http.cookiejar.MozillaCookieJar(str(source))
try:
    jar.load(ignore_discard=True, ignore_expires=True)
except Exception:
    raise SystemExit('Invalid Netscape cookie file; contents were not printed.')
if not any(c.domain.lstrip('.').endswith('youtube.com') for c in jar):
    raise SystemExit('No YouTube cookies found; export cookies from youtube.com.')
cookies = source.read_text().strip() + '\n'
value = cookies.replace("'", "\\'")
target = root / '.env.instabox'
old = target.read_text()
# Imported cookies always occupy the final assignment in this private file.
before = old.split('YOUTUBE_COOKIES=', 1)[0]
target.write_text(before.rstrip() + "\nYOUTUBE_COOKIES='" + value + "'\n")
target.chmod(0o600)
cmd = ['docker', 'compose', '-f', 'docker-compose.online.yml', '-f', 'docker-compose.instabox.yml']
subprocess.run(cmd + ['config', '--quiet'], cwd=root, check=True)
subprocess.run(cmd + ['up', '-d', '--no-deps', '--wait', 'backend'], cwd=root, check=True)
source.unlink()
print('Cookies imported privately; backend healthy; uploaded copy removed.')
