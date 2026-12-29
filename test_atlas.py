import hashlib,json,random,tempfile,unittest
from pathlib import Path
from PIL import Image
from spritepagepacker.core import AtlasError,Rect,pack,inspect,gather,find_layout

def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class AtlasTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.inputs=self.root/'inputs';self.inputs.mkdir()
        for i,(name,w,h) in enumerate([('dot',1,1),('thin',2,27),('wide',29,3),('odd',9,11),('透明',8,8),('CLEAR',7,13),('Tall',11,25)]):
            img=Image.new('RGBA',(w,h));img.putdata([(x*17%256,y*29%256,(x+y+i*9)%256,0 if name=='CLEAR' or (x+y)%3==0 else (x*7+y*13+1)%256) for y in range(h) for x in range(w)]);img.save(self.inputs/(name+('.PNG' if name=='Tall' else '.png')))
        self.hashes={p.name:hashfile(p) for p in self.inputs.iterdir()}
    def tearDown(self): self.tmp.cleanup()
    def verify_unchanged(self):self.assertEqual({p.name:hashfile(p) for p in self.inputs.iterdir()},self.hashes)
    def test_roundtrip_extrusion_padding_nonoverlap(self):
        out=self.root/'atlas';r=pack([self.inputs],out,maxsize=128,padding=2,extrude=3);meta=json.loads((out/'atlas.json').read_text());img=Image.open(out/'atlas.png').convert('RGBA');info=meta['meta'];self.assertEqual(img.size,(info['size']['w'],info['size']['h']));self.assertEqual(len(meta['frames']),len(self.hashes));self.assertEqual(r['sprite_count'],len(self.hashes))
        alloc=[]
        for p in self.inputs.iterdir():
            orig=Image.open(p).convert('RGBA');f=meta['frames'][p.stem]['frame'];x,y,w,h=(f[k] for k in ('x','y','w','h'));self.assertEqual((w,h),orig.size);self.assertEqual(img.crop((x,y,x+w,y+h)).tobytes(),orig.tobytes());self.assertEqual(meta['frames'][p.stem]['sourceSize'],{'w':w,'h':h})
            rect=Rect(x-5,y-5,w+10,h+10);self.assertTrue(Rect(0,0,*img.size).contains(rect));self.assertTrue(all(not rect.intersects(q) for q in alloc));alloc.append(rect)
            for yy in range(-5,h+5):
                for xx in range(-5,w+5):
                    if -3<=xx<w+3 and -3<=yy<h+3:self.assertEqual(img.getpixel((x+xx,y+yy)),orig.getpixel((max(0,min(w-1,xx)),max(0,min(h-1,yy)))))
                    else:self.assertEqual(img.getpixel((x+xx,y+yy)),(0,0,0,0))
        self.verify_unchanged()
    def test_deterministic_reordered_inputs(self):
        a=self.root/'one';b=self.root/'two';files=list(self.inputs.iterdir());opts={'maxsize':128,'padding':2,'extrude':1};pack(files,a,**opts);pack(list(reversed(files)),b,**opts)
        for n in ('atlas.png','atlas.json','report.json','preview.html'):self.assertEqual(hashfile(a/n),hashfile(b/n))
    def test_exact_fit_and_overflow(self):
        d=self.root/'exact';d.mkdir();Image.new('RGBA',(8,4),(1,2,3,4)).save(d/'a.png');r=pack([d],self.root/'exactout',maxsize=8,padding=0,extrude=0);self.assertEqual(r['dimensions'],[8,4])
        pot=pack([self.inputs],self.root/'pot',maxsize=128,power_of_two=True);self.assertTrue(all(v&(v-1)==0 for v in pot['dimensions']))
        with self.assertRaises(AtlasError):pack([d],self.root/'too-small',maxsize=8,padding=1,extrude=0)
        self.assertFalse((self.root/'too-small').exists())
    def test_protect_source_and_destination(self):
        out=self.root/'existing';out.mkdir();(out/'atlas.png').write_bytes(b'old')
        with self.assertRaises(AtlasError):pack([self.inputs],out)
        self.assertEqual((out/'atlas.png').read_bytes(),b'old')
        with self.assertRaises(AtlasError):pack([self.inputs],self.inputs)
        self.verify_unchanged()
    def test_duplicate_invalid_and_settings(self):
        other=self.root/'other';other.mkdir();Image.new('RGBA',(3,3)).save(other/'DOT.PNG')
        with self.assertRaises(AtlasError):pack([self.inputs,other],self.root/'dups')
        broken=self.root/'broken.png';broken.write_bytes(b'not png')
        with self.assertRaises(AtlasError):pack([broken],self.root/'brokenout')
        with self.assertRaises(AtlasError):pack([self.root/'missing.png'],self.root/'noout')
        with self.assertRaises(AtlasError):pack([self.inputs],self.root/'badopts',padding=-1)
        for name in ('dups','brokenout','noout','badopts'):self.assertFalse((self.root/name).exists())
    def test_symlink_rejected(self):
        link=self.root/'alias.png'
        try:link.symlink_to(self.inputs/'dot.png')
        except (OSError,NotImplementedError):self.skipTest('symlinks unsupported')
        with self.assertRaises(AtlasError):inspect([link])
    def test_many_mixed(self):
        d=self.root/'many';d.mkdir();rng=random.Random(44)
        for i in range(300):Image.new('RGBA',(rng.randrange(5,48),rng.randrange(5,48)),(i%256,100,200,255)).save(d/f'sprite-{i:03}.png')
        ss=gather([d]);w,h,layout=find_layout(ss,maxsize=1024,padding=2,extrude=1);rects=list(layout.values());self.assertEqual(len(rects),300);self.assertTrue(all(Rect(0,0,w,h).contains(r) for r in rects));self.assertTrue(all(not a.intersects(b) for i,a in enumerate(rects) for b in rects[:i]))
if __name__=='__main__':unittest.main()
