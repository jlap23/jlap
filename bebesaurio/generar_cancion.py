import numpy as np, json, wave, sys
SR=44100; BPM=140; BEAT=60/BPM; BAR=4*BEAT; E8=BEAT/2
rng=np.random.default_rng(7)
TOTAL_BARS=98
N=int((TOTAL_BARS*BAR+4)*SR)
drum=np.zeros(N); bass=np.zeros(N); gtr=np.zeros(N); lead=np.zeros(N); pad=np.zeros(N); fx=np.zeros(N)
m2f=lambda m:440*2**((m-69)/12)
def at(t):return int(t*SR)
def add(buf,t,sig,g=1.0):
    i=at(t);j=min(N,i+len(sig))
    if i<N: buf[i:j]+=sig[:j-i]*g
def env(n,a=.005,d=None,rel=.03):
    e=np.ones(n);na=max(1,int(a*SR));e[:na]=np.linspace(0,1,na)
    nr=min(n,int(rel*SR));e[-nr:]*=np.linspace(1,0,nr)
    if d:e*=np.exp(-np.arange(n)/SR/d)
    return e
def saw(f,dur,h=None,det=0):
    n=int(dur*SR);t=np.arange(n)/SR;out=np.zeros(n);K=h or int(min(40,6000/f))
    for k in range(1,K+1):out+=np.sin(2*np.pi*f*k*t+det*k)/k
    return out
def sq(f,dur,vib=0):
    n=int(dur*SR);t=np.arange(n)/SR;ph=2*np.pi*f*t+vib*np.sin(2*np.pi*5.5*t)*np.clip(t/.3,0,1)
    out=np.zeros(n)
    for k in range(1,16,2):out+=np.sin(k*ph)/k*(1 if k*f<7000 else 0)
    return out
# ---------- drums ----------
def kick(t,g=1):
    n=int(.4*SR);tt=np.arange(n)/SR;f=45+110*np.exp(-tt*28);ph=2*np.pi*np.cumsum(f)/SR
    add(drum,t,(np.sin(ph)*np.exp(-tt*9)+rng.standard_normal(n)*np.exp(-tt*300)*.3)*g*1.0)
def snare(t,g=1):
    n=int(.3*SR);tt=np.arange(n)/SR;nz=rng.standard_normal(n);nz=np.diff(nz,prepend=0)*.6
    add(drum,t,(nz*np.exp(-tt*14)*.55+np.sin(2*np.pi*190*tt)*np.exp(-tt*25)*.5)*g)
def hat(t,g=1,op=False):
    n=int((.25 if op else .06)*SR);tt=np.arange(n)/SR;nz=np.diff(np.diff(rng.standard_normal(n),prepend=0),prepend=0)
    add(drum,t,nz*np.exp(-tt*(9 if op else 60))*.09*g)
def crash(t,g=1):
    n=int(2.2*SR);tt=np.arange(n)/SR;nz=np.diff(rng.standard_normal(n),prepend=0)
    add(drum,t,nz*np.exp(-tt*2.2)*.22*g)
def tom(t,f,g=1):
    n=int(.35*SR);tt=np.arange(n)/SR;ff=f*(1+.5*np.exp(-tt*20));add(drum,t,np.sin(2*np.pi*np.cumsum(ff)/SR)*np.exp(-tt*8)*.7*g)
def beat_rock(b0,bars,open_hat=False,crash1=True):
    for b in range(bars):
        t=(b0+b)*BAR
        if crash1 and b%8==0:crash(t)
        kick(t);kick(t+2*BEAT);kick(t+2.5*BEAT,.8)
        if b%2==1:kick(t+3.5*BEAT,.6)
        snare(t+BEAT);snare(t+3*BEAT)
        for e in range(8):hat(t+e*E8,1 if e%2==0 else .6,open_hat and e%2==1)
def beat_verse(b0,bars):
    for b in range(bars):
        t=(b0+b)*BAR
        kick(t);kick(t+1.5*BEAT,.7);kick(t+2*BEAT)
        snare(t+BEAT,.8);snare(t+3*BEAT,.8)
        for e in range(8):hat(t+e*E8,.8 if e%2==0 else .45)
def fill(bar):
    t=bar*BAR+2*BEAT
    for i,f in enumerate([220,220,160,160,120,120,95,95]):tom(t+i*E8/2,f)
    snare(t+1.75*BEAT,.9)
# ---------- harmony ----------
ROOT={'E':40,'F#':42,'G':43,'A':45,'B':47,'C#':49,'D':38,'G#':44,'D#':39}
def bassline(b0,chords,style='eighth',tr=0):
    for i,c in enumerate(chords):
        r=ROOT[c]+tr-12 if ROOT[c]+tr>45 else ROOT[c]+tr
        for e in range(8):
            if style=='half' and e%4:continue
            d=E8*.9 if style=='eighth' else BEAT*1.9
            s=saw(m2f(r),d,h=14)*env(int(d*SR),.004,None,.02);add(bass,(b0+i)*BAR+e*E8,s,.42)
def power(t,root,dur,mute=False,g=1):
    n=int(dur*SR);s=np.zeros(n)
    for iv in (0,7,12):
        f=m2f(root+iv)
        for dt in (-.06,.06):s+=saw(f*2**(dt/12),dur,h=int(min(30,5000/f)))
    s=np.tanh(s*(2.2 if mute else 3.2))
    s*=env(n,.003,.12 if mute else 1.4,.03)
    add(gtr,t,s,.16*g)
def guitar(b0,chords,mode='open',tr=0):
    for i,c in enumerate(chords):
        r=ROOT[c]+tr;r=r if r<50 else r-12;t=(b0+i)*BAR
        if mode=='mute':
            for e in range(8):power(t+e*E8,r,E8*.95,True,.9)
        elif mode=='open':
            for k,(o,d) in enumerate([(0,1.5),(1.5,1),(2.5,1.5)]):power(t+o*BEAT,r,d*BEAT*.97,False,1 if k==0 else .8)
        elif mode=='whole':power(t,r,BAR*.98)
def padch(b0,chords,tr=0):
    Q={'E':[64,68,71],'B':[63,66,71],'C#':[64,68,73],'A':[64,69,73],'G':[62,67,71],'F#':[66,70,73],'G#':[63,68,72],'D':[62,66,69]}
    for i,c in enumerate(chords):
        for m in Q[c]:
            d=BAR;n=int(d*SR);t=np.arange(n)/SR;s=(np.sin(2*np.pi*m2f(m+tr)*t)+.3*np.sin(4*np.pi*m2f(m+tr)*t))*env(n,.2,None,.3)
            add(pad,(b0+i)*BAR,s,.05)
# ---------- lead melody ----------
def melody(b0,notes,tr=0,vol=1,bright=False):
    t=b0*BAR
    for m,d in notes:
        dur=d*E8
        if m is not None:
            s=sq(m2f(m+tr),dur*.92,vib=.35 if dur>.3 else .1);s=np.tanh(s*1.6)*env(len(s),.006,None,.04)
            if bright:s+=np.sin(2*np.pi*m2f(m+tr+12)*np.arange(len(s))/SR)*env(len(s),.004,.25)*.35
            add(lead,t,s,.13*vol)
        t+=dur
def W(a,b,c,d):return [(a,1),(b,1),(c,1),(d,1)]
R=lambda n:[(None,n)]
CH_MEL=(W(64,64,68,66)+W(64,64,68,66)+W(68,68,71,68)+R(4)+
        W(66,66,71,68)+W(66,66,71,68)+W(71,71,75,71)+R(4)+
        W(68,68,73,71)+W(68,68,73,71)+W(73,73,76,73)+R(4)+
        W(73,73,71,69)+W(71,71,69,68)+W(69,69,68,66)+[(68,1),(66,1),(64,2)])
CH_CH=['E','E','B','B','C#','C#','A','B']
VA=[(59,1),(59,1),(64,1),(64,1),(66,1),(66,1),(68,1),(68,1),(66,1),(66,1),(64,1),(66,1),(68,2),(None,2)]
VB=[(68,1),(68,1),(71,1),(71,1),(69,1),(69,1),(68,1),(66,1),(64,1),(66,1),(68,1),(66,1),(64,2),(None,2)]
VB2=VB[:-2]+[(68,1),(71,1),(None,2)]
VB2=[(68,1),(68,1),(71,1),(71,1),(69,1),(69,1),(68,1),(66,1),(64,1),(66,1),(68,1),(71,1),(71,2),(None,2)]
V_MEL=VA+VB+VA+VB2
V_CH=['E','A','E','B','C#','A','B','B']
LA=[(76,1),(75,1),(73,1),(71,1),(73,1),(71,1),(68,1),(71,1),(68,1),(66,1),(64,2),(None,4)]
BR_LINE=[(64,1),(66,1),(68,1),(68,1),(68,1),(66,1),(68,1),(71,1),(73,2),(71,1),(68,1),(66,2),(None,2)]
BR_MEL=LA+BR_LINE+LA+[(64,1),(66,1),(68,1),(71,1),(73,1),(71,1),(73,1),(76,1),(75,2),(73,1),(75,1),(76,2),(None,2)]
BR_CH=['A','B','E','C#','A','B','A','B']
# solo: pentatonic runs
PENT=[64,66,68,71,73,76,78,80,83]
def solo_mel():
    out=[];r=np.random.default_rng(3);i=3
    for bar in range(8):
        pat=[1,1,1,1,2,1,1] if bar%2==0 else [1,1,1,1,1,1,2]
        for d in pat:
            i=int(np.clip(i+r.choice([-2,-1,1,1,2]),0,len(PENT)-1));out.append((PENT[i],d))
    out[-1]=(76,2);return out
# ---------- arrangement ----------
lyr=[];secs=[]
def sec(name,b0,bars):secs.append({'name':name,'t':round(b0*BAR,3),'end':round((b0+bars)*BAR,3)})
def lines(b0,texts,each=2):
    for k,tx in enumerate(texts):lyr.append({'t':round((b0+k*each)*BAR,3),'end':round((b0+(k+1)*each)*BAR,3),'text':tx})
CHO=['Bebesaurio, Bebesaurio, Bebesaurio','Bebesaurio, Bebesaurio, Bebesaurio','Bebesaurio, Bebesaurio, Bebesaurio','Bebesaurio, Bebesaurio, Bebesaurio, Bebesaurio']
b=0
# intro riff E G A
sec('intro',0,4)
for i in range(4):
    t=i*BAR
    for o,c,d in [(0,'E',1),(1,'E',.5),(1.5,'G',1),(2.5,'A',1),(3.5,'E',.5)]:power(t+o*BEAT,ROOT[c] if ROOT[c]<50 else ROOT[c]-12,d*BEAT*.95)
    for e in range(8):
        r0=ROOT[['E','E','E','G','G','A','A','E'][e]];add(bass,t+e*E8,saw(m2f(r0-12 if r0>45 else r0),E8*.9,h=14)*env(int(E8*.9*SR),.004,None,.02),.42 if i>=1 else 0)
beat_rock(2,1,crash1=False);hat(0,.8);fill(3)
lyr.append({'t':0,'end':round(4*BAR,3),'text':'🦖  ¡Bebesaurio!  🦖'})
b=4
def chorus(b0,tr=0,last=False):
    sec('coro',b0,8);beat_rock(b0,8,open_hat=True);bassline(b0,CH_CH,tr=tr);guitar(b0,CH_CH,'open',tr);padch(b0,CH_CH,tr);melody(b0,CH_MEL,tr);lines(b0,CHO)
def verse(b0,texts):
    sec('verso',b0,8);beat_verse(b0,8);bassline(b0,V_CH);guitar(b0,V_CH,'mute');melody(b0,V_MEL,vol=.8);lines(b0,texts,2);fill(b0+7)
chorus(b);b+=8
verse(b,['Despierta el Bebesaurio, se asoma a la ventana,','ve a Marte rojo y a Venus brillando en la mañana.','Mercurio va corriendo, Saturno con su anillo,','¡y Júpiter, el gigante, más grande que un castillo!']);b+=8
chorus(b);b+=8
verse(b,['Cuenta con sus garritas del uno hasta el diez,','dos y dos son cuatro, ¡y lo cuenta otra vez!','Bloques de colores que se juntan al saltar:','tres y tres son seis… ¡ya aprendió a sumar!']);b+=8
chorus(b);b+=8
# bridge
sec('puente',b,8)
for k in range(8):
    t=(b+k)*BAR;kick(t);snare(t+2*BEAT,.9);kick(t+2.5*BEAT,.6)
    for e in range(4):hat(t+e*BEAT,.7,True)
bassline(b,BR_CH,'half');guitar(b,BR_CH,'whole');padch(b,BR_CH);melody(b,BR_MEL,vol=1,bright=True)
lines(b,['La la la la la la la la la la la','Plutón, Ceres y Eris, planetas enanitos','La la la la la la la la la la la','¡giran con el Sol, chiquitos y bonitos!']);fill(b+7);b+=8
# solo
sec('solo',b,8);beat_rock(b,8,True);bassline(b,CH_CH);guitar(b,CH_CH,'open');melody(b,solo_mel(),vol=1.1,bright=True)
lyr.append({'t':round(b*BAR,3),'end':round((b+8)*BAR,3),'text':'🎸 ¡Solo de guitarra! 🎸'});b+=8
verse(b,['Llega al kínder rugiendo con su mochila espacial,','sabe de cometas, ¡es un dino genial!','Con cola de cohete y estrellas en la piel,','¡el más listo del universo… y papá lo quiere a él!']);b+=8
chorus(b);b+=8
# key change +2 final chorus (twice)
for x in range(2):
    sec('coro final',b,8);beat_rock(b,8,True);bassline(b,CH_CH,tr=2);guitar(b,CH_CH,'open',2);padch(b,CH_CH,2);melody(b,CH_MEL,2,bright=x==1);lines(b,CHO);b+=8
# outro
sec('final',b,4)
fill(b-1)
crash(b*BAR,1.4);kick(b*BAR,1.3);power(b*BAR,42,BAR*2.6,False,1.3);add(bass,b*BAR,saw(m2f(30),BAR*2.5,h=20)*env(int(BAR*2.5*SR),.004,1.5),.5)
for i in range(6):snare(b*BAR+BAR*2.6+i*E8/2,.6+i*.08)
tr_t=b*BAR+BAR*3;crash(tr_t,1.5);kick(tr_t,1.3)
n=int(2.6*SR);tt=np.arange(n)/SR
f=np.interp(tt,[0,.4,2.6],[70,95,55]);ph=2*np.pi*np.cumsum(f)/SR
roar=sum(np.sin(k*ph)/k for k in range(1,25))*(1+.6*np.sin(2*np.pi*28*tt))+rng.standard_normal(n)*.5
roar=np.convolve(roar,np.ones(9)/9,'same');roar=np.tanh(roar*2)*env(n,.08,None,.9)*np.clip(1-tt/2.6,0,1)**.5
add(fx,tr_t,roar,.45)
lyr.append({'t':round(b*BAR,3),'end':round(b*BAR+BAR*3,3),'text':'Bebesaurio…'})
lyr.append({'t':round(tr_t,3),'end':round(tr_t+3,3),'text':'¡¡ROAAAR!! 🦖'})
END=tr_t+3.2
# ---------- mix ----------
def lp(x,k=9):return np.convolve(x,np.hanning(k)/np.hanning(k).sum(),'same')
gtr=lp(gtr,7)
def delay(x,t,fb,mix):
    d=at(t);y=x.copy()
    for i in range(1,4):y[d*i:]+=x[:-d*i]*(fb**i)*mix
    return y
lead=delay(lead,E8*1.5,.45,.5)
import numpy as _n
for nm,x in [('drum',drum),('bass',bass),('gtr',gtr),('lead',lead),('pad',pad)]:print(nm,round(float(_n.sqrt((x**2).mean())),4))
L=drum*.6+bass*.3+gtr*1.3+lead*2.0+pad*1.5+fx
Rr=drum*.6+bass*.3+np.roll(gtr,at(.012))*1.3+np.roll(lead,at(.008))*1.95+pad*1.5+fx
st=np.stack([L,Rr],1)[:at(END)]
st=np.tanh(st/np.max(np.abs(st))*1.5)*.89
with wave.open(sys.argv[1],'wb') as w:
    w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((st*32767).astype('<i2').tobytes())
json.dump({'bpm':BPM,'dur':round(END,2),'lyrics':lyr,'sections':secs},open(sys.argv[2],'w'),ensure_ascii=False,indent=0)
print('dur',END)
