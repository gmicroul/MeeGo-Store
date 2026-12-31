from PIL import Image,ImageDraw
from pathlib import Path

for i in range(5):
    img=Image.new('RGBA',(320,320))
    for dy,c in ((10,'#ffffff'),(0,'#242224')):
        layer=Image.new('RGBA',img.size)
        d=ImageDraw.Draw(layer)
        if i==0:
            d.line([(42,154),(283,154)],fill=c,width=42)
            d.line([(140,53),(39,154),(140,255)],fill=c,width=42,joint='curve')
            for x,y in [(140,53),(140,255),(283,154),(39,154)]:d.ellipse((x-20,y-20,x+20,y+20),fill=c)
        elif i==1:
            d.polygon([(29,145),(160,34),(291,145),(270,169),(244,148),(244,266),(186,266),(186,215),(133,215),(133,266),(76,266),(76,148),(49,169)],fill=c)
        elif i==2:
            for y in (55,146,237):
                d.rounded_rectangle((32,y-16,87,y+36),18,fill=c)
                d.rounded_rectangle((129,y-16,286,y+36),14,fill=c)
        elif i==3:
            d.ellipse((21,18,251,248),outline=c,width=40)
            d.line((205,204,277,276),fill=c,width=54)
            d.ellipse((250,249,304,303),fill=c)
        else:
            d.ellipse((91,3,229,172),fill=c)
            d.polygon([(99,74),(222,74),(222,148),(201,177),(201,198),(240,229),(284,253),(296,282),(232,299),(160,304),(88,299),(24,282),(36,253),(80,229),(119,198),(119,177),(99,148)],fill=c)
        img.alpha_composite(layer,(0,dy))
    img.resize((100,100),Image.Resampling.LANCZOS).save(Path(__file__).resolve().parents[1]/'app'/f'nav{i}.png')
