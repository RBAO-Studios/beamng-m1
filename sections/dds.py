"""DXT1 textures with every smaller size, so the game has nothing to convert."""
from PIL import Image
def dds(fn,im):                          # DXT1 with every smaller size, so the game has nothing to convert
    import io,struct
    w,h=im.size;W,H=w,h;body=b'';k=0;head=None
    while True:
        f=io.BytesIO();im.resize((max(4,w),max(4,h)),Image.BOX).save(f,'DDS',pixel_format='DXT1');b=f.getvalue();head=head or bytearray(b[:128]);body+=b[128:128+max(1,(w+3)//4)*max(1,(h+3)//4)*8];k+=1
        if w==h==1:break
        w,h=max(1,w//2),max(1,h//2)
    struct.pack_into('<I',head,8,0xA1007);struct.pack_into('<I',head,20,W*H//2);struct.pack_into('<I',head,28,k);struct.pack_into('<I',head,108,0x401008);
    if '.color.' in fn:                   # say that the colours are sRGB, or the game shows them too pale
        head[84:88]=b'DX10';body=struct.pack('<5I',72,3,0,1,0)+body
    open(fn,'wb').write(bytes(head)+body)
