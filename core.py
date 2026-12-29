"""Pack original PNG pixel data into a nonrotating sprite atlas."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import hashlib, json, math, shutil, tempfile
from PIL import Image, UnidentifiedImageError
from .preview import preview_html

MAX_SPRITES=2048
MAX_DIM=8192
class AtlasError(ValueError):
    """An invalid input or impossible packing request."""

@dataclass(frozen=True)
class Rect:
    x:int; y:int; w:int; h:int
    @property
    def right(self): return self.x+self.w
    @property
    def bottom(self): return self.y+self.h
    def intersects(self,b):return self.x<b.right and self.right>b.x and self.y<b.bottom and self.bottom>b.y
    def contains(self,b):return self.x<=b.x and self.y<=b.y and self.right>=b.right and self.bottom>=b.bottom

@dataclass
class Sprite:
    path:Path; name:str; image:Image.Image; sha256:str; file_size:int
    @property
    def w(self):return self.image.width
    @property
    def h(self):return self.image.height

def gather(inputs):
    paths=[]
    for value in inputs:
        raw=Path(value).expanduser()
        if raw.is_symlink():raise AtlasError(f'Symbolic links are not supported: {raw}')
        if raw.is_dir():
            children=sorted((p for p in raw.iterdir() if p.suffix.lower()=='.png'),key=lambda p:p.name.casefold())
            if not children:raise AtlasError(f'No PNG files in directory: {raw}')
            paths.extend(children)
        elif raw.is_file() and raw.suffix.lower()=='.png':paths.append(raw)
        else:raise AtlasError(f'Expected an existing PNG file or directory: {raw}')
    if not paths:raise AtlasError('Supply at least one PNG sprite.')
    if len(paths)>MAX_SPRITES:raise AtlasError(f'At most {MAX_SPRITES} sprites per atlas.')
    names=set();sprites=[];pixels=0
    for p in paths:
        if p.is_symlink() or not p.is_file():raise AtlasError(f'Expected a regular PNG file: {p}')
        p=p.resolve();name=p.stem
        if name.casefold() in names:raise AtlasError(f'Duplicate frame name: {name}. Rename one source PNG.')
        names.add(name.casefold())
        try:
            with Image.open(p) as original:
                if original.format!='PNG':raise AtlasError(f'Not a PNG: {p.name}')
                if getattr(original,'n_frames',1)!=1:raise AtlasError(f'Animated PNG is unsupported: {p.name}')
                if max(original.size)>MAX_DIM or min(original.size)<1:raise AtlasError(f'Sprite dimensions must be 1–{MAX_DIM}: {p.name}')
                pixels+=original.width*original.height
                if pixels>MAX_DIM*MAX_DIM:raise AtlasError('Input pixel budget exceeded (64 megapixels maximum).')
                # Explicit conversion to RGBA preserves the decoded RGBA pixel values; never resize or rotate.
                im=original.convert('RGBA');im.load()
        except (UnidentifiedImageError,OSError,Image.DecompressionBombError) as e:
            raise AtlasError(f'Could not decode {p.name}: {e}') from e
        sprites.append(Sprite(p,name,im,hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_size))
    return sorted(sprites,key=lambda s:(s.name.casefold(),s.name))

def split_free(free,used):
    result=[]
    for r in free:
        if not r.intersects(used):result.append(r);continue
        if used.x>r.x:result.append(Rect(r.x,r.y,used.x-r.x,r.h))
        if used.right<r.right:result.append(Rect(used.right,r.y,r.right-used.right,r.h))
        if used.y>r.y:result.append(Rect(r.x,r.y,r.w,used.y-r.y))
        if used.bottom<r.bottom:result.append(Rect(r.x,used.bottom,r.w,r.bottom-used.bottom))
    # Free boxes can overlap but cannot contain used pixels. Drop duplicates/contained boxes.
    result=list(dict.fromkeys(r for r in result if r.w>0 and r.h>0))
    return [r for i,r in enumerate(result) if not any(j!=i and q.contains(r) for j,q in enumerate(result))]

def try_pack(sprites,width,height,margin):
    free=[Rect(0,0,width,height)];out={}
    # Largest side first, then area, then name, to keep placement deterministic.
    for s in sorted(sprites,key=lambda s:(-max(s.w,s.h),-s.w*s.h,-s.h,-s.w,s.name.casefold(),s.name)):
        w,h=s.w+2*margin,s.h+2*margin
        choices=[r for r in free if w<=r.w and h<=r.h]
        if not choices:return None
        r=min(choices,key=lambda r:(min(r.w-w,r.h-h),max(r.w-w,r.h-h),r.y,r.x))
        used=Rect(r.x,r.y,w,h);out[s.name]=used;free=split_free(free,used)
    return out

def try_shelf(sprites,width,height,margin):
    """Linear-ish large-set fallback: stable best-fit horizontal shelves."""
    shelves=[];out={};bottom=0
    for s in sorted(sprites,key=lambda s:(-s.h,-s.w,s.name.casefold(),s.name)):
        w,h=s.w+2*margin,s.h+2*margin
        if w>width or h>height:return None
        possible=[row for row in shelves if h<=row[1] and row[2]+w<=width]
        if possible:row=min(possible,key=lambda a:(width-a[2]-w,a[1]-h,a[0]))
        else:
            if bottom+h>height:return None
            row=[bottom,h,0];shelves.append(row);bottom+=h
        out[s.name]=Rect(row[2],row[0],w,h);row[2]+=w
    return out

def dimensions(maxsize,neededw,neededh,area,power_of_two=False):
    powers=[1]
    while powers[-1]*2<=maxsize:powers.append(powers[-1]*2)
    if power_of_two:
        dims=powers
        widths=[w for w in dims if w>=neededw];heights=[h for h in dims if h>=neededh]
    else:
        # Bounded compact search, plus exact minimum sizes and power-of-two/final limits.
        cap=min(maxsize,max(neededw,neededh,math.ceil(math.sqrt(area)*2.5)))
        step=max(1,math.ceil(cap/32))
        grid=set(range(step,cap+1,step))|set(powers)|{maxsize,cap}
        widths=sorted(w for w in grid|{neededw} if neededw<=w<=maxsize)
        heights=sorted(h for h in grid|{neededh} if neededh<=h<=maxsize)
    return sorted(((w,h) for w in widths for h in heights if w*h>=area),key=lambda sz:(sz[0]*sz[1],max(sz),abs(sz[0]-sz[1]),sz[0],sz[1]))

def find_layout(sprites,maxsize=2048,padding=2,extrude=1,power_of_two=False):
    for value,name,lo,hi in [(maxsize,'Maximum atlas dimension',1,MAX_DIM),(padding,'Padding',0,64),(extrude,'Extrusion',0,16)]:
        if not isinstance(value,int) or isinstance(value,bool) or not lo<=value<=hi:raise AtlasError(f'{name} must be an integer {lo}–{hi}.')
    margin=padding+extrude
    area=sum((s.w+2*margin)*(s.h+2*margin) for s in sprites)
    mw=max(s.w+2*margin for s in sprites);mh=max(s.h+2*margin for s in sprites)
    if area>maxsize**2 or max(mw,mh)>maxsize:raise AtlasError(f'Sprites plus padding cannot fit a {maxsize}×{maxsize} atlas. Increase --max-size or use fewer sprites.')
    candidates=dimensions(maxsize,mw,mh,area,power_of_two)
    # Heuristic search is intentionally bounded; always consider the largest allowed page.
    attempts=candidates[:160]
    if candidates and candidates[-1] not in attempts:attempts.append(candidates[-1])
    for w,h in attempts:
        result=(try_shelf if len(sprites)>256 else try_pack)(sprites,w,h,margin)
        if result is not None:return w,h,result
    raise AtlasError(f'Packing did not fit inside {maxsize}×{maxsize}. Increase --max-size or split the selection.')

def paste_with_extrusion(atlas,image,x,y,e):
    atlas.paste(image,(x,y))  # No mask: preserve even the RGB values of transparent pixels.
    if not e:return
    w,h=image.size
    atlas.paste(image.crop((0,0,1,h)).resize((e,h),Image.Resampling.NEAREST),(x-e,y))
    atlas.paste(image.crop((w-1,0,w,h)).resize((e,h),Image.Resampling.NEAREST),(x+w,y))
    atlas.paste(image.crop((0,0,w,1)).resize((w,e),Image.Resampling.NEAREST),(x,y-e))
    atlas.paste(image.crop((0,h-1,w,h)).resize((w,e),Image.Resampling.NEAREST),(x,y+h))
    for px,py,dx,dy in [(0,0,-e,-e),(w-1,0,w,-e),(0,h-1,-e,h),(w-1,h-1,w,h)]:
        atlas.paste(Image.new('RGBA',(e,e),image.getpixel((px,py))),(x+dx,y+dy))

def get_inspection(sprites):
    area=sum(s.w*s.h for s in sprites)
    return {'sprite_count':len(sprites),'source_bytes':sum(s.file_size for s in sprites),'source_pixels':area,'largest_width':max(s.w for s in sprites),'largest_height':max(s.h for s in sprites),'sprites':[{'name':s.name,'file':s.path.name,'width':s.w,'height':s.h,'bytes':s.file_size,'sha256':s.sha256} for s in sprites]}

def inspect(inputs):return get_inspection(gather(inputs))

def pack(inputs,outdir,*,maxsize=2048,padding=2,extrude=1,power_of_two=False):
    dest=Path(outdir).expanduser().absolute()
    if dest.exists() or dest.is_symlink():raise AtlasError('Output directory already exists. Choose a new directory; originals are never overwritten.')
    if not dest.parent.is_dir():raise AtlasError('Output parent folder must already exist.')
    sprites=gather(inputs);w,h,layout=find_layout(sprites,maxsize,padding,extrude,power_of_two)
    atlas=Image.new('RGBA',(w,h),(0,0,0,0));frames={};margin=padding+extrude
    for s in sprites:
        r=layout[s.name];x,y=r.x+margin,r.y+margin
        paste_with_extrusion(atlas,s.image,x,y,extrude)
        frames[s.name]={'frame':{'x':x,'y':y,'w':s.w,'h':s.h},'rotated':False,'trimmed':False,'spriteSourceSize':{'x':0,'y':0,'w':s.w,'h':s.h},'sourceSize':{'w':s.w,'h':s.h}}
    input_info=get_inspection(sprites)
    meta={'app':'SpritePagePacker','version':'0.1.0','image':'atlas.png','format':'RGBA8888','size':{'w':w,'h':h},'scale':1,'padding':padding,'extrude':extrude,'origin':'top-left','power_of_two':power_of_two}
    report={'sprite_count':len(sprites),'source_bytes':input_info['source_bytes'],'source_pixels':input_info['source_pixels'],'atlas_pixels':w*h,'content_utilization_percent':round(input_info['source_pixels']/(w*h)*100,2),'padded_utilization_percent':round(sum(r.w*r.h for r in layout.values())/(w*h)*100,2),'dimensions':[w,h],'source_frames':input_info['sprites']}
    # Build and independently re-decode before publishing a new directory.
    with tempfile.TemporaryDirectory(prefix='.spritepagepacker-',dir=dest.parent) as temp:
        tmp=Path(temp);atlas.save(tmp/'atlas.png',format='PNG',optimize=True)
        with Image.open(tmp/'atlas.png') as check:
            for s in sprites:
                f=frames[s.name]['frame'];crop=check.crop((f['x'],f['y'],f['x']+f['w'],f['y']+f['h']))
                if crop.tobytes()!=s.image.tobytes():raise AtlasError(f'Internal image verification failed for {s.name}.')
        report['atlas_png_bytes']=(tmp/'atlas.png').stat().st_size
        data={'frames':frames,'meta':meta}
        (tmp/'atlas.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        (tmp/'preview.html').write_text(preview_html(data,report),encoding='utf-8')
        (tmp/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        created=False;written=[]
        try:
            dest.mkdir(exist_ok=False);created=True
            for name in ('atlas.png','atlas.json','report.json','preview.html'):
                target=dest/name
                with target.open('xb') as f:
                    written.append(target)
                    with (tmp/name).open('rb') as src:shutil.copyfileobj(src,f)
        except OSError as e:
            if created:
                for target in written:target.unlink(missing_ok=True)
                try: dest.rmdir()
                except OSError:pass
            raise AtlasError(f'Could not create atlas output folder safely: {e}') from e
    return {'output':str(dest),**report}
