"""Rebuild the editable schematic, footprint/symbol libraries and board placement.

Run in a scratch directory with Python 3. The released PCB also includes routing.
"""
import csv
import json
import uuid
from pathlib import Path

def uid(key):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "sgidialboxx:carrier-a:" + key))

P = {}
def part(ref, val, pins, nets, package, pos):
    assert len(pins)==len(nets)
    P[ref]=(val,pins,nets,package,pos)

def header(ref,val,nets,x,y,names=None):
    part(ref,val,names or nets,nets,'HDR'+str(len(nets)),(x,y))
def passive(ref,val,a,b,x,y,package="CHIP"):
    part(ref,val,['1','2'],[a,b],package,(x,y))

# Panel harnesses. The external LED chain is independent of the encoder wiring.
gpio=[32,33,25,26,27,14,13,4,18,19,34,35,36,39,23,15]
ab=[]
for i in range(8):
    a,b=f'A{i}',f'B{i}'
    ab.extend([a,b])
    header(f'J{i+1}',f'ENC{i} PEC11R',[a,b,f'SW{i}','GND'],6+18*(i%4),8+12*(i//4))
header('J9','ESP32 encoder inputs 0-3',ab[:8],5,33,[f'IO{x}' for x in gpio[:8]])
header('J10','ESP32 encoder inputs 4-7',ab[8:],5,40,[f'IO{x}' for x in gpio[8:]])
header('J11','ESP32 control and rails',['GND','3V3','SDA','SCL','TX_TTL','RX_TTL','LED_GPIO12'],5,50,
       ['GND','3V3','IO21','IO22','IO17','IO16','IO12'])
header('J12','5V regulated input',['5V','GND'],5,77)
header('J13','Pixel chain input',['5V','DIN','GND'],52,77)
header('J14','RS232 to panel harness',['TD_BOX','RD_BOX','SG_CTS','SG_DCD','GND'],59,58)
part('U1','PCF8574P',['A0','A1','A2','P0','P1','P2','P3','VSS','P4','P5','P6','P7','INT','SCL','SDA','VDD'],
     ['GND']*3+[f'SW{i}' for i in range(4)]+['GND']+[f'SW{i}' for i in range(4,8)]+[None,'SCL','SDA','3V3'],'DIP16',(32,29))
part('U2','MAX3232CPE+',['C1+','V+','C1-','C2+','C2-','V-','T2OUT','R2IN','R2OUT','T2IN','T1IN','R1OUT','R1IN','T1OUT','GND','VCC'],
     ['C1P','VP','C1N','C2P','C2N','VN','ASSERTED','GND',None,'GND','TX_TTL','RX_TTL','RD_BOX','T1OUT','GND','3V3'],'DIP16',(53,29))
part('U3','SN74AHCT125N',['1OE#','1A','1Y','2OE#','2A','2Y','GND','3Y','3A','3OE#','4Y','4A','4OE#','VCC'],
     ['GND','LED_GPIO12','LED_5V','5V','GND',None,'GND',None,'GND','5V',None,'GND','5V','5V'],'DIP14',(33,55))
for i,signals in enumerate([ab[:8],ab[8:],[f'SW{i}' for i in range(8)]]):
    part(f'RN{i+1}','10k x8 bussed',['COM']+[str(k+1) for k in range(8)],['3V3']+signals,'SIP9',(5+25*i,26))
for i,signal in enumerate(ab):
    passive(f'C{i+1}','100n opt',signal,'GND',5+4.4*i,14)
for i,(a,b,x,y) in enumerate([('C1P','C1N',48,31),('C2P','C2N',48,38),('VP','GND',47,34.5),('GND','VN',48,42),
                              ('3V3','GND',64,31),('3V3','GND',43,32),('5V','GND',42,51)]):
    passive(f'C{i+17}','100n',a,b,x,y)
passive('C24','470u 10V','5V','GND',19,76,'RAD5')
passive('C25','10u 10V','3V3','GND',15,58,'RAD2')
for i,(v,a,b,x,y) in enumerate([('4k7','3V3','SDA',25,48),('4k7','3V3','SCL',25,51),
        ('100R','T1OUT','TD_BOX',64,47),('1k','ASSERTED','SG_CTS',64,50),('1k','ASSERTED','SG_DCD',64,53),
        ('330R','LED_5V','DIN',33,74),('47k','LED_GPIO12','GND',27,58)]):
    passive(f'R{i+1}',v,a,b,x,y)

def pads(pkg):
    if pkg.startswith('DIP'):
        n=int(pkg[3:])//2
        return [(0,2.54*i) for i in range(n)]+[(7.62,2.54*i) for i in reversed(range(n))]
    if pkg.startswith(('SIP','HDR')):
        return [(2.54*i,0) for i in range(int(pkg[3:]))]
    return [(0,0),({'CHIP':2.0,'RAD2':2.0,'RAD5':5.0}[pkg],0)]

def fp(pkg):
    ps=pads(pkg); sm=pkg=='CHIP'
    pitchbox=(min(x for x,y in ps)-1,min(y for x,y in ps)-1,max(x for x,y in ps)+1,max(y for x,y in ps)+1)
    x,y,X,Y=pitchbox
    graphics=f'(fp_rect (start {x} {y}) (end {X} {Y}) (stroke (width 0.12) (type default)) (fill none) (layer "F.Fab"))'
    if not sm:
        graphics+=f'(fp_line (start -1.15 -1.25) (end 0.8 -1.25) (stroke (width .2) (type default)) (layer "F.SilkS"))'
    return graphics

def padtext(pkg,n,x,y,net=''):
    if pkg=='CHIP':
        return f'(pad "{n}" smd rect (at {x} {y}) (size 1.15 1.4) (layers "F.Cu" "F.Paste" "F.Mask") {net})'
    drill=.8 if pkg.startswith(('DIP','SIP','RAD')) else 1.0
    return f'(pad "{n}" thru_hole {"rect" if n==1 else "circle"} (at {x} {y}) (size 1.65 1.65) (drill {drill}) (layers "*.Cu" "*.Mask") {net})'

def effects(n=1.27):
    return f'(effects (font (size {n} {n})))'

def build():
    name='SGI-Carrier'
    Path(name+'.kicad_pro').write_text(json.dumps({'meta':{'filename':name+'.kicad_pro','version':1}},indent=2)+'\n')
    pretty=Path('SGI.pretty');pretty.mkdir(exist_ok=True)
    nets=sorted({n for _,_,ns,_,_ in P.values() for n in ns if n})
    netid={n:i+1 for i,n in enumerate(nets)}
    for package in {p[3] for p in P.values()}:
        body=fp(package)+''.join(padtext(package,i,x,y) for i,(x,y) in enumerate(pads(package),1))
        (pretty/(package+'.kicad_mod')).write_text(f'(footprint "{package}" (version 20240108) (generator pcbnew) (layer "F.Cu") {body})')
    board=['(kicad_pcb (version 20240108) (generator pcbnew) (general (thickness 1.6)) (paper "A4")',
           '(layers (0 "F.Cu" signal) (31 "B.Cu" signal) (35 "F.Paste" user "F.Paste") (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen") (38 "B.Mask" user) (39 "F.Mask" user) (44 "Edge.Cuts" user) (49 "F.Fab" user)) (setup (pad_to_mask_clearance 0))',
           '(net 0 "")',*(f'(net {i} "{n}")' for n,i in netid.items()),
           '(gr_rect (start 0 0) (end 78 85) (stroke (width .05) (type default)) (fill none) (layer "Edge.Cuts"))']
    libs=[]; placed=[]; sheet=uid('sheet'); sx=29.21; sy=16.51
    for ref,(val,pins,ns,pkg,(x,y)) in P.items():
        symbol=ref
        ident=uid(ref)
        brd=f'(footprint "SGI:{pkg}" (layer "F.Cu") (uuid {uid("fp"+ref)}) (at {x} {y}) (path "/{ident}")'
        rx,ry=(4.5,0) if ref in ('R2','R4','R5') else ((3.8,2) if ref=='U1' else (0,-2.25))
        brd+=f'(property "Reference" "{ref}" (at {rx} {ry}) (layer "F.SilkS") {effects(.8)}) (property "Value" "{val}" (at 0 2.4) (layer "F.Fab") {effects(.8)})'+fp(pkg)
        for i,((xx,yy),net) in enumerate(zip(pads(pkg),ns),1):
            brd+=padtext(pkg,i,xx,yy,f'(net {netid[net]} "/{net}")' if net else '')
        board.append(brd+')')
        # Local labels and copper share the normal KiCad "/" sheet prefix.
        height=2.54*len(pins)
        if sy+height+13>280: sx+=74.93;sy=16.51
        if sx>390: raise ValueError('sheet overflow')
        sy=round(sy/1.27)*1.27
        props=lambda key,v,dx,dy: f'(property "{key}" "{v}" (at {dx:.3f} {dy:.3f} 0) {effects()})'
        lib=f'(symbol "SGI:{symbol}" (in_bom yes) (on_board yes) '+props('Reference',ref.rstrip('0123456789'),10.16,5.08)+props('Value',val,10.16,2.54)
        lib+=f'(symbol "{symbol}_0_1" (rectangle (start 0 1.27) (end 20.32 {-height+1.27}) (stroke (width .254) (type default)) (fill (type background)))) (symbol "{symbol}_1_1"'
        for i,pin in enumerate(pins):
            kind='passive'
            if (ref,i) in [('J11',1),('J12',0),('J12',1)]: kind='power_out'
            if ref=='U1': kind=('input' if i in (0,1,2,13) else 'open_collector' if i==12 else 'bidirectional' if i not in (7,15) else 'power_in')
            if ref=='U2': kind='output' if i in (6,8,11,13) else 'input' if i in (7,9,10,12) else 'passive'
            if ref=='U3': kind='tri_state' if i in (2,5,7,10) else 'input' if i not in (6,13) else 'passive'
            lib+=f'(pin {kind} line (at -2.54 {-2.54*i:.3f} 0) (length 2.54) (name "{pin}" {effects(.9)}) (number "{i+1}" {effects(.8)}))'
        libs.append(lib+'))')
        placement=f'(symbol (lib_id "SGI:{symbol}") (at {sx:.3f} {sy:.3f} 0) (unit 1) (in_bom yes) (on_board yes) (uuid {ident})'
        placement+=props('Reference',ref,sx+10.16,sy-5.08)+props('Value',val,sx+10.16,sy-2.54)
        placement+=f'(property "Footprint" "SGI:{pkg}" (at {sx:.3f} {sy:.3f} 0) (effects (font (size 1 1)) (hide yes)))'
        placed.append(placement+f'(instances (project "{name}" (path "/{sheet}" (reference "{ref}") (unit 1)))))')
        for i,net in enumerate(ns):
            py=sy+2.54*i; px=sx-2.54; end=px-10.16
            if net:
                placed.extend([f'(wire (pts (xy {px:.3f} {py:.3f}) (xy {end:.3f} {py:.3f})) (stroke (width 0) (type default)) (uuid {uid(ref+str(i)+"wire")}))',
                   f'(label "{net}" (at {end:.3f} {py:.3f} 0) (effects (font (size 1.0 1.0)) (justify left bottom)) (uuid {uid(ref+str(i)+"label")}))'])
            else: placed.append(f'(no_connect (at {px:.3f} {py:.3f}) (uuid {uid(ref+str(i)+"nc")}))')
        sy+=height+11.43
    for n,i in netid.items(): board[board.index(f'(net {i} "{n}")')]=f'(net {i} "/{n}")'
    for x,y in [(3.5,3.5),(74.5,3.5),(3.5,81),(74.5,81)]:
        board.append(f'(gr_circle (center {x} {y}) (end {x+1.6} {y}) (stroke (width .05) (type default)) (fill none) (layer "Edge.Cuts"))')
    Path(name+'.kicad_pcb').write_text('\n'.join(board)+')\n')
    # A2 landscape allows the five functional connector/logic columns.
    Path(name+'.kicad_sch').write_text(f'(kicad_sch (version 20250114) (generator eeschema) (uuid {sheet}) (paper "A2") (title_block (title "SGI Dial Box | ESP32 controller carrier") (rev "A")) (lib_symbols '+'\n'.join(libs)+')\n'+'\n'.join(placed)+f'(sheet_instances (path "/" (page "1"))))\n')
    Path('SGI.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator kicad_symbol_editor) '+'\n'.join(s.replace('"SGI:', '"',1) for s in libs)+')\n')
    for prefix,suffix in [('fp','pretty'),('sym','kicad_sym')]:
        Path(prefix+'-lib-table').write_text(f'({prefix}_lib_table (version 7) (lib (name "SGI")(type "KiCad")(uri "${{KIPRJMOD}}/SGI.{suffix}")(options "")(descr "")))\n')
    with Path('carrier-BOM.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['Ref','Value','Package']);w.writerows((r,v,p) for r,(v,_,_,p,_) in P.items())
if __name__=='__main__':build()
