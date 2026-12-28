set -eu
cd "$(dirname "$0")"
echo "ef128016dd1e51c59178c827ed5b8aa3322c57afa8675d930f8109505542ad74  $SDK" | sha256sum -c -
mkdir -p bin
unzip -jo "$SDK" 'lib/net462/*Core.dll' 'lib/net462/*WinForms.dll' build/native/x64/WebView2Loader.dll LICENSE.txt -d bin
mv bin/LICENSE.txt bin/WebView2-LICENSE.txt
cd bin
${MCS:-mcs} -target:winexe -platform:x64 -win32icon:../../payload/office.ico -out:RecordBook.exe -r:System.Drawing -r:System.Windows.Forms -r:Microsoft.Web.WebView2.Core.dll -r:Microsoft.Web.WebView2.WinForms.dll ../RecordBook.cs
