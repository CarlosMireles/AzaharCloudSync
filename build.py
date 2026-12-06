"""Build on the target OS: Python needed only by the builder, never end users."""
from pathlib import Path
import sys,subprocess,shutil,zipfile
from PIL import Image
BASE=Path(__file__).parent.resolve()
def build():
 if sys.platform not in ('win32','darwin'):raise SystemExit('Compila en Windows o macOS para generar sus ejecutables nativos.')
 image=Image.open(BASE/'assets/logo.png').convert('RGBA')
 suffix='.ico' if sys.platform=='win32' else '.icns';icon=BASE/'assets'/('app'+suffix)
 if suffix=='.ico':image.save(icon,sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
 else:image.resize((1024,1024)).save(icon)
 args=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--windowed','--onedir','--name','AzaharCloudSync','--icon',str(icon),'--add-data',str(BASE/'assets')+':assets','--collect-submodules','keyring.backends']
 if sys.platform=='darwin':args+=['--osx-bundle-identifier','com.carlosmireles.azaharcloudsync']
 subprocess.run(args+[str(BASE/'app.py')],cwd=BASE,check=True)
 target=BASE/'release'/'AzaharCloudSync';target.mkdir(parents=True,exist_ok=True)
 source=BASE/'dist'/('AzaharCloudSync.app' if sys.platform=='darwin' else 'AzaharCloudSync')
 if sys.platform=='darwin':
  # ditto preserves the bundle's framework symlinks.
  subprocess.run(['/usr/bin/ditto',str(source),str(target/source.name)],check=True)
 else:shutil.copytree(source,target,dirs_exist_ok=True)
 for folder in ('credentials','games'):
  (target/folder).mkdir(exist_ok=True)
  for p in (BASE/folder).glob('*.md'):shutil.copy2(p,target/folder/p.name)
 shutil.copy2(BASE/'README.md',target/'LEEME.md')
 shutil.copy2(BASE/'docs/MIGRACION.md',target/'MIGRACION.md')
 personal=BASE/'configuracion-migracion-carlos.json'
 if personal.is_file():shutil.copy2(personal,target/personal.name)
 # Credentials intentionally excluded from public CI builds. Put the OAuth desktop JSON
 # in release/AzaharCloudSync/credentials locally before distributing a personal build.
 archive=BASE/'release'/('AzaharCloudSync-'+('Windows-x64' if sys.platform=='win32' else 'macOS-'+__import__('platform').machine())+'.zip')
 if sys.platform=='darwin':subprocess.run(['/usr/bin/ditto','-c','-k','--sequesterRsrc','--keepParent',str(target),str(archive)],check=True)
 else:
  with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
   for p in target.rglob('*'):
    if p.is_file():z.write(p,Path('AzaharCloudSync')/p.relative_to(target))
 print(archive)
if __name__=='__main__':build()
