"""Build the site and copy it into a docaura.github.io checkout under /trendynews/.

    python publish_docaura.py /path/to/docaura.github.io
"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
dest_repo = sys.argv[1]
subprocess.run([sys.executable, os.path.join(ROOT, "build.py")], check=True)
pub = os.path.join(ROOT, "public")
for d, _, fs in os.walk(pub):
    for f in fs:
        if f.endswith((".html", ".xml", ".txt")):
            p = os.path.join(d, f)
            h = open(p, encoding="utf-8").read()
            h = re.sub(r'(href|src)="/(?!/)', r'\1="/trendynews/', h)
            open(p, "w", encoding="utf-8").write(h)
for f in ("ads.txt", "robots.txt"):
    if os.path.exists(os.path.join(pub, f)):
        os.remove(os.path.join(pub, f))
target = os.path.join(dest_repo, "trendynews")
shutil.rmtree(target, ignore_errors=True)
shutil.copytree(pub, target)
shutil.rmtree(pub)
print("Copied site to", target)
