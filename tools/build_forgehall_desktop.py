"""Build the Windows x64 WebView2 shell under the ignored .research directory."""
import hashlib
import os
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src/research/workstation"
OUT = ROOT / ".research/desktop"
VERSION = "1.0.4370.26"
SHA = "1c0dacac84b70109b3fd42f90c53a0ba942abc3a87590d7a4e0ccd86e4a06cf4"


def main():
    compiler = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    OUT.mkdir(parents=True, exist_ok=True)
    package = OUT / "webview2.zip"
    if not package.exists():
        url = ("https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/"
               f"{VERSION}/microsoft.web.webview2.{VERSION}.nupkg")
        urllib.request.urlretrieve(url, package)
    if hashlib.sha256(package.read_bytes()).hexdigest() != SHA:
        raise ValueError("Unexpected WebView2 package digest")
    refs = ["Microsoft.Web.WebView2.Core.dll", "Microsoft.Web.WebView2.WinForms.dll"]
    with zipfile.ZipFile(package) as sdk:
        for entry in ["LICENSE.txt", "build/native/x64/WebView2Loader.dll",
                      *["lib/net462/" + ref for ref in refs]]:
            (OUT / Path(entry).name).write_bytes(sdk.read(entry))
    subprocess.run([compiler, "/nologo", "/target:winexe", "/platform:x64",
                    "/out:ForgeHall.exe", "/win32icon:" + str(SRC / "web/forgehall.ico"),
                    *["/reference:" + ref for ref in refs], SRC / "ForgeHall.cs"],
                   cwd=OUT, check=True)
    (OUT / "python.txt").write_text(sys.executable, encoding="utf-8")


if __name__ == "__main__":
    main()
