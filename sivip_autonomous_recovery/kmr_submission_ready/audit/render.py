from PIL import Image,ImageChops
import subprocess
from pathlib import Path
dest=Path('audit/pages');dest.mkdir(exist_ok=True)
for name,folder,n,cols in [('main','manuscript',10,5),('supplement','supplement',4,4)]:
    subprocess.run(['pdftoppm','-r','150','-png',folder+'/'+name+'.pdf',str(dest/name)],check=True)
    sheets=sorted(dest.glob(name+'-*.png'));assert len(sheets)==n
    for part in range(n//cols):
        out=Image.new('RGB',(cols*388,550),'#ccd2d5')
        for j,p in enumerate(sheets[part*cols:(part+1)*cols]):
            im=Image.open(p).convert('RGB')
            x,y,r,b=ImageChops.difference(im,Image.new('RGB',im.size,'white')).getbbox()
            print(p.name,im.size,x,y,im.width-r,im.height-b)
            assert min(x,y,im.width-r,im.height-b)>15
            im.thumbnail((383,545))
            out.paste(im,(j*388,0))
        out.save(dest/(name+str(part)+'.png'))
