# checks the charts
import re,collections
S=[5,6,7,8,7,6,5]; L=[7,8,9,10,9,8,7]
STD=[2,3,3,4,4,5,5,6,6,8,8,9,9,10,10,11,11,12]
BIG=[2,2,3,3,3,4,4,4,5,5,5,6,6,6,8,8,8,9,9,9,10,10,10,11,11,11,12,12]
C={
'DosOrillas':[("~PF~~ HWM~~f FPWH~~g ~MFDP^~h WHPF~~p MW~~~m ~~~~w",STD,[3,4,5,8,9,10],"",[]),
 ("~PFW~~h HWMPF~~w FPWHM~~~f ~MFDPHF^~g WHPFM~~~h MWHPW~~p ~~~~~mw",BIG,[3,4,5,6,8,9,10,11],"",[])],
'Collar':[("FP~HW WM~~MF ~~~~~~~ PH~~^~FP ~~~~~~~ hw~~pm dm~gf",[3,4,4,5,5,6,8,9,9,10,10,11],[3,5,6,8,9,10,11],"",[]),
 ("FP~W~HM WM~PF~FP ~~~~~~~~~ HW~~gw~~MF ~~~~^~~~~ PH~hf~WP FW~d~HM",[2,3,3,3,4,4,4,5,5,5,6,6,8,8,9,9,9,10,10,10,11,11,12],[5,6,8,9],"",[])],
'Bruma':[("FP~?? HWM~?? PFW~??? ~MHP^??? WFD~??? PWM~?? FH~??",STD,[],"fhpwmgwm~~~~~~~~~",[3,4,5,6,8,9,10,11]),
 ("FPW~??? HWMF~??? PFWHP~??? MHDFWM^??? WPFMP~??? FWHP~??? HMF~???",sorted(BIG+[4]),[],"fhpwmgwmfg~~~~~~~~~~~",[3,4,4,5,6,8,9,10,10,11])],
'Faros':[("!~^~! m~FP~p ~~WMF~~ !~PHDW~! ~~FHP~~ f~WM~g !~~~!",[3,4,4,5,5,6,8,8,9,9,10,10,11],[5,6,9,10],"",[]),
 ("!~~^~~! m~~FPW~p ~~MFHPW~~ !~WHMDFP~! ~~FPWHM~~ f~~WFP~g !~~!~~!",[2,3,3,4,4,4,5,5,5,6,6,8,8,9,9,9,10,10,11,11,12],[5,6,9,10],"",[])],
'Guarida':[("FP~HW MW~~FP HF~&~WM PD~~~~HF WM~g~FP ~~~~~~ p~m~w",sorted(STD+[4]),[5,6,9,10],"",[]),
 ("FPW~HWF MWH~~PMF HFP~&~FPW PDM~~~~HWM WFH~g~PHF ~~~~~~~~ p~m~f~w",sorted(BIG+[4]),[4,6,8,9,10],"",[])],
'Ferias':[("~g~g~ ~~~^~~ ~~FPH~~ g~WMDF~g ~HPWF~~ ~MWP~~ ~~~~g",[3,4,4,5,5,6,8,8,9,9,10,10,11],[3,4,5,9,10],"",[]),
 ("g~~g~~g ~~~^~~~~ ~~FPHWM~~ g~WMDFHP~g ~~PWFMW~~ ~~~HFP~~ g~~~~~g",STD,[3,4,5,8,9,10,11],"",[])],
}
bad=0
for n,two in C.items():
    for size,(ch,home,far,pool,pd) in zip((S,L),two):
        rows=ch.split(); assert [len(r) for r in rows]==size,(n,[len(r) for r in rows],size)
        s=''.join(rows); H=[c for c in s if c.isupper()]; F=[c for c in s if c.islower()]
        ok=len(H)-H.count('D')==len(home) and len(F)-F.count('d')==len(far) and s.count('?')==len(pool) and sum(c!='~' and c!='d' for c in pool)==len(pd) and ('D' in H or 'd' in F) and sum(c in '^&' for c in s)==1
        # home/far/fog never touch
        pos={}; i=0; cells={}
        for r,c in enumerate(size):
            for k in range(c): cells[(max(size)+1-c+2*k,r)]=s[i]; i+=1
        touch=0
        for (x,r),c in cells.items():
            for dx,dr in((2,0),(1,1),(-1,1)):
                o=cells.get((x+dx,r+dr))
                if o and c not in '~^!&' and o not in '~^!&' and (c.isupper()!=o.isupper() or (c=='?')!=(o=='?')): touch+=1
        print(n,sum(size),'home',len(H),dict(collections.Counter(H)),'far',len(F),'ok',ok,'touch',touch)
def lst(v): return '['+', '.join(map(str,v))+']'
out=[]
for n,two in C.items():
    out.append(f"        .{n} => if large {{")
    for k in (1,0):
        ch,h,f,p,pd=two[k]
        out.append(f'            MareasChart {{')
        out.append(f'                hexes: "{ch}"'); out.append(f'                home: {lst(h)}'); out.append(f'                far: {lst(f)}')
        if p: out.append(f'                fog: "{p}"'); out.append(f'                under: {lst(pd)}')
        out.append('            }')
        out.append('        } else {' if k==1 else '        }')
open('/tmp/charts.blood','w').write('\n'.join(out))
