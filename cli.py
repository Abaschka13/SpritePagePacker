"""The local command-line interface."""
import argparse,json,sys
from . import __version__
from .core import inspect,pack,AtlasError

def main(argv=None):
    p=argparse.ArgumentParser(prog='spritepagepacker',description='Local, deterministic PNG sprite atlas packer • no network')
    p.add_argument('--version',action='version',version=__version__)
    sub=p.add_subparsers(dest='command',required=True)
    for command in ('inspect','pack'):
        a=sub.add_parser(command,help='Inspect a set of PNG sprites' if command=='inspect' else 'Pack PNG sprites to a new atlas output folder')
        a.add_argument('inputs',nargs='+',help='Individual .png files or non-recursive directories');a.add_argument('--json',action='store_true',help='Print machine-readable summary')
        if command=='pack':
            a.add_argument('-o','--output',required=True,help='New output directory')
            a.add_argument('--max-size',type=int,default=2048,help='Max width and height in px; default 2048')
            a.add_argument('--padding',type=int,default=2,help='Transparent gap outside per-frame extrusion; default 2')
            a.add_argument('--extrude',type=int,default=1,help='Duplicated border pixels; default 1')
            a.add_argument('--power-of-two',action='store_true',help='Use only power-of-two atlas dimensions')
    args=p.parse_args(argv)
    try:
        if args.command=='inspect':result=inspect(args.inputs)
        else:result=pack(args.inputs,args.output,maxsize=args.max_size,padding=args.padding,extrude=args.extrude,power_of_two=args.power_of_two)
        if args.json:print(json.dumps(result,indent=2,ensure_ascii=False))
        else:
            print(f"Sprites: {result['sprite_count']} | Source pixels: {result['source_pixels']:,} | Source bytes: {result['source_bytes']:,}")
            if args.command=='pack':
                print(f"Atlas: {result['dimensions'][0]}×{result['dimensions'][1]} | Content usage: {result['content_utilization_percent']}% | PNG bytes: {result['atlas_png_bytes']:,}")
                print(f"Saved atlas.png, atlas.json, report.json and preview.html in {result['output']}")
            else:
                for s in result['sprites']:print(f"  {s['name']}: {s['width']}×{s['height']}")
        return 0
    except (AtlasError,OSError,ValueError) as e:print('SpritePagePacker: '+str(e),file=sys.stderr);return 2
