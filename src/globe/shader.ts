// An engraved globe. Every mark is fixed to the ground, so hachures and stipple
// turn with the world instead of sliding across it. The canvas is transparent
// where the paper is bare, so the globe prints onto whatever is behind it.

export const VERT = `#version 300 es
in vec2 a;void main(){gl_Position=vec4(a,0.,1.);}`

// Pass 1, once at load: turn elevation into slope, and pack it with elevation.
export const RELIEF = `#version 300 es
precision highp float;uniform sampler2D uH;uniform vec2 uT;out vec4 o;
float e(vec2 p){float s=texture(uH,p).r;return s*s*6.5;}
void main(){vec2 uv=gl_FragCoord.xy*uT;float c=max(.12,cos((.5-uv.y)*3.14159265));vec2 d=uT*1.5;
float x=(e(uv+vec2(d.x,0.))-e(uv-vec2(d.x,0.)))/c,y=e(uv-vec2(0.,d.y))-e(uv+vec2(0.,d.y));
vec2 s=-vec2(x,y)*1.15;float m=length(s);s*=m>0.?(1.-exp(-m))/m:0.;o=vec4(s*.5+.5,texture(uH,uv).r,1.);}`

export const GLOBE = `#version 300 es
precision highp float;
uniform vec2 uRes,uC,uLL;uniform float uDpr,uR,uCell,uOn,uSpin;uniform vec3 uTint,uInk;uniform sampler2D uCoast,uRel,uRange;out vec4 o;
const vec3 PAPER=vec3(.914,.898,.847);const float PI=3.14159265;
float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec2 h2(vec2 p){return vec2(h(p),h(p+17.3));}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
float fb(vec2 p){return n(p)*.5+n(p*2.1+3.)*.3+n(p*4.3+9.)*.2;}
vec2 uvOf(vec2 ll){return vec2(ll.x/360.+.5,.5-ll.y/180.);}
float coast(vec2 ll,float lod){float t=textureLod(uCoast,uvOf(ll),lod).r*2.-1.;return sign(t)*t*t*4.2;}
void main(){
 vec2 px=vec2(gl_FragCoord.x,uRes.y-gl_FragCoord.y)/uDpr;vec2 q=(px-uC)/uR;q.y=-q.y;float r=length(q);float aa=.6/uDpr;
 vec3 col=PAPER;float ink=0.;vec3 L=normalize(vec3(-.56,.60,.57));
 // Cast shadow on the paper, stippled.
 if(r>1.-2./uR){vec2 sc=(px-uC)/uR-vec2(.075,.10);float sh=smoothstep(1.13,.90,length(sc))*.40*smoothstep(-.35,.55,dot(normalize(px-uC+1e-4),vec2(.6,.75)));
  vec2 wh=uRes/uDpr;sh*=smoothstep(0.,uR*.09,wh.y-px.y)*(uR<230.?smoothstep(0.,uR*.09,wh.x-px.x):1.);  // never end in a straight line
  if(sh>.004){float c=2.;vec2 ci=floor(px/c);for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec2 k=ci+vec2(i,j);vec2 cc=(k+.5+(h2(k)-.5)*.64)*c;float rad=c*(.11+.42*sh)*step(h(k+5.7),smoothstep(.0,.30,sh));ink=max(ink,smoothstep(rad+aa,rad-aa,length(px-cc))*step(.01,rad)*.72);}}
 }
 float disk=smoothstep(1.+aa/uR,1.-aa/uR,r);
 if(r<1.){
  float z=sqrt(max(1e-5,1.-r*r));vec3 nv=vec3(q,z);float cl=cos(uLL.y),sl=sin(uLL.y);
  float y1=nv.y*cl+nv.z*sl,z1=-nv.y*sl+nv.z*cl;float lat=degrees(asin(clamp(y1,-1.,1.)));float lon=degrees(uLL.x+atan(nv.x,z1));lon=mod(lon+180.,360.)-180.;vec2 ll=vec2(lon,lat);
  float dpp=57.29578/uR;                       // degrees per css pixel at the centre
  float zz=max(z,.10);float lod=clamp(log2(dpp/uDpr/.08789/ sqrt(zz)),0.,4.);
  float sd=coast(ll,lod);float land=smoothstep(-.35,.35,sd/(dpp));
  float ndl=dot(nv,L);float dark=smoothstep(.50,-.55,ndl);     // the unlit side
  float cosl=max(.02,cos(radians(lat)));
  vec2 rg=texture(uRange,uvOf(ll)).rg*uOn;
  // Washes: a cool breath of sea, bare paper land, and pigment only where the plant grows.
  float gr=fb(vec2(lon*cosl,lat)*.55)*.55+fb(px*.45)*.45;
  float shore=exp(min(sd,0.)/1.5);
  vec3 sea=vec3(.905,.935,.925)*(1.-.075*shore)*(1.+.05*(gr-.5));vec3 ground=vec3(1.012,1.004,.985);
  vec3 wash=mix(sea,ground,land);
  float nat=smoothstep(.30,.62,rg.r)*land,intro=smoothstep(.34,.60,rg.g)*land*(1.-nat);
  vec3 pig=pow(max(uTint,vec3(.02)),vec3(.62))*1.10;
  wash*=mix(vec3(1.),pig,nat*(.90+.34*(gr-.5)));
  wash*=mix(vec3(1.),mix(vec3(1.),pig,.24),intro);
  wash*=1.-.10*dark;col=PAPER*wash;
  // Marks fixed to the ground: hachures on slopes, dots in shade.
  float c=uCell;float row=floor((lat+90.)/c);float m=0.;
  for(int j=-1;j<=1;j++){float rj=row+float(j);float la=(rj+.5)*c-90.;if(abs(la)>89.5)continue;float N=max(3.,floor(360.*cos(radians(la))/c));float w=360./N;float cx=floor((lon+180.)/w);
   for(int i=-1;i<=1;i++){float ci=mod(cx+float(i)+N,N);vec2 id=vec2(ci,rj);vec2 jt=(h2(id)-.5)*.66;float lo=(cx+float(i)+.5+jt.x)*w-180.;float lt=la+jt.y*c;
    vec4 re=textureLod(uRel,uvOf(vec2(lo,lt)),max(0.,log2(c/.1758)-.6));vec2 s=re.rg*2.-1.;float mg=length(s);vec2 dn=mg>.001?s/mg:vec2(0.,1.);
    float shade=dot(dn,vec2(.7071,-.7071));float hill=smoothstep(.05,.62,mg)*(.42+.58*smoothstep(-.55,.75,shade));
    float D=clamp(hill*.92+dark*(.60-.14*hill),0.,1.);
    float keep=step(h(id+5.7),smoothstep(.02,.26,D));vec2 e=vec2((lon-lo)*cosl,lat-lt)/c;
    float st=smoothstep(.06,.30,hill);vec2 pe=vec2(dot(e,dn),dot(e,vec2(-dn.y,dn.x)));pe.x/=mix(1.,2.5,st);
    float rad=(.10+.40*pow(D,.9))*mix(1.,.78,st)*keep;float af=aa/(c/dpp)/mix(1.,.62,1.-zz);m=max(m,smoothstep(rad+af,rad-af,length(pe))*step(.01,rad));}}
  float inkN=nat*.5;ink=max(ink,m*mix(.66,.80,land));
  // Waterlines: engravers ruled the sea away from the shore, wider and lighter each time.
  float gd=max(1e-4,length(vec2(dFdx(sd),dFdy(sd)))*uDpr);      // degrees per css px, here
  if(sd<0.){float d=-sd/dpp;const float g=1.34,a=7.4;float k=log(1.+d/a)/log(g);float kd=gd/dpp/((d+a)*log(g));float fr=abs(fract(k)-.5);float ln=(.5-fr)/max(kd,1e-4);float id=floor(k+.5);
   float wl=mix(.34,.16,clamp(id/7.,0.,1.));float on=smoothstep(wl+aa,wl-aa,ln)*step(.5,k)*smoothstep(4.05,3.0,-sd)*smoothstep(.42,.22,kd);ink=max(ink,on*mix(.78,.34,clamp(id/7.,0.,1.)));}
  // Graticule and the two tropics.
  float fy=fwidth(lat)*uDpr,fx=min(fwidth(lon),fwidth(mod(lon+360.,360.)))*uDpr;float seaA=mix(.30,.11,land);
  float gy=abs(fract(lat/15.+.5)-.5)*15./max(fy,1e-4),gx=abs(fract(lon/15.+.5)-.5)*15./max(fx,1e-4);float cap=step(abs(lat),75.5);
  ink=max(ink,smoothstep(.75,.0,min(gy,gx+99.*(1.-cap)))*seaA);
  float tr=abs(abs(lat)-23.44)/max(fy,1e-4);ink=max(ink,smoothstep(.95,.15,tr)*step(.42,fract(lon/3.))*mix(.62,.40,land));
  ink=max(ink,smoothstep(1.0,.2,abs(lat)/max(fy,1e-4))*mix(.55,.30,land));
  // The coast, heavier on the side away from the light.
  vec2 gs=vec2(coast(ll+vec2(.35/cosl,0.),lod+1.)-coast(ll-vec2(.35/cosl,0.),lod+1.),coast(ll+vec2(0.,.35),lod+1.)-coast(ll-vec2(0.,.35),lod+1.));
  float away=dot(normalize(gs+1e-5),vec2(-.70,.70));float cw=.30+.55*smoothstep(-.2,1.,away);
  float cd=abs(sd)/gd;ink=max(ink,smoothstep(cw+aa,cw-aa,cd)*.93);
  // Edge of the native range, drawn like a hand-colored boundary.
  float ed=abs(rg.r-.46)/max(1e-4,length(vec2(dFdx(rg.r),dFdy(rg.r)))*uDpr);col=mix(col,PAPER*pig*pig*.62,smoothstep(1.6,.4,ed)*land*step(.02,uOn)*.8*step(.05,rg.r));
  // Introduced ground is ruled, so the difference never rests on color alone.
  float hv=(lon*.62+lat)/(dpp*4.4);float hw=max(length(vec2(dFdx(hv),dFdy(hv)))*uDpr,1e-4);if(abs(lon)>179.)hw=1.;float hs=(.5-abs(fract(hv)-.5))/hw;col=mix(col,PAPER*pig*pig*.55,smoothstep(.26+aa,.26-aa,hs)*intro*.62*smoothstep(.5,.3,hw));
  vec3 ic=mix(uInk,pig*pig*.30,nat*.75);col=mix(col,ic,ink);ink=0.;
  col=mix(PAPER,col,disk);
 }
 // Rim, heavier in shade.
 float rw=.55+.75*smoothstep(-.4,.9,dot(normalize(px-uC+1e-4),vec2(.6,.75)));ink=max(ink,smoothstep(rw+.6,rw-.4,abs(r-1.)*uR)*.9);
 col=mix(col,uInk,ink);
 float A=clamp(1.-min(min(col.r/PAPER.r,col.g/PAPER.g),col.b/PAPER.b),0.,1.);vec3 lift=max(col-PAPER,0.);
 A=max(A,step(.0005,max(lift.r,max(lift.g,lift.b)))*.5);o=vec4(max(col-(1.-A)*PAPER,0.),A);
}`

// Pressed specimens, one mark per half-degree cell.
export const DOT_V = `#version 300 es
in vec3 p;uniform vec2 uRes,uC,uLL;uniform float uDpr,uR,uSize;out float v;
void main(){float la=radians(p.x),d=radians(p.y)-uLL.x;float cl=cos(uLL.y),sl=sin(uLL.y);float x=cos(la)*sin(d),y1=sin(la),z1=cos(la)*cos(d);
vec3 q=vec3(x,y1*cl-z1*sl,y1*sl+z1*cl);vec2 s=(uC+vec2(q.x,-q.y)*uR)*uDpr;v=smoothstep(.02,.22,q.z);
gl_Position=vec4(s.x/uRes.x*2.-1.,1.-s.y/uRes.y*2.,0.,1.);gl_PointSize=q.z>0.?(uSize*(1.+.42*p.z)+1.4)*uDpr:0.;}`
export const DOT_F = `#version 300 es
precision mediump float;in float v;uniform vec3 uInk;uniform float uOn;out vec4 o;
void main(){float d=length(gl_PointCoord-.5);float k=smoothstep(.36,.26,d),halo=smoothstep(.5,.40,d)*.55;vec3 paper=vec3(.914,.898,.847);float a=max(k,halo)*v*uOn;o=vec4(mix(paper,uInk,k)*a,a);}`
