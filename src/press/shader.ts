// The press. It prints a specimen from small maps the way a stipple engraver and a
// colorist would: a flat wash, dots that swell in shade and lean along the form, a contour.
// Output is transparent where the paper is bare.

export const VERT = `#version 300 es
in vec2 a;out vec2 v;void main(){v=vec2(a.x*.5+.5,.5-a.y*.5);gl_Position=vec4(a,0.,1.);}`

const COMMON = `
const vec3 PAPER=vec3(.914,.898,.847),INK=vec3(.13,.115,.10);
float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec2 h2(vec2 p){return vec2(h(p),h(p+17.3));}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
float fb(vec2 p){return n(p)*.5+n(p*2.1+3.)*.3+n(p*4.3+9.)*.2;}
vec4 bare(vec3 col){float A=clamp(1.-min(min(col.r/PAPER.r,col.g/PAPER.g),col.b/PAPER.b),0.,1.);return vec4(max(col-(1.-A)*PAPER,0.),A);}
`

export const PLATE = `#version 300 es
precision highp float;precision highp sampler2D;in vec2 v;out vec4 o;
uniform sampler2D aW,aR,aL,aA,bW,bR,bL,bA,uM;            // a = whole, b = section, M = liquid mask
uniform vec2 uS;uniform float uC,uD,uP,uTwo;uniform vec2 uLight;uniform vec4 uKnife,uTint;uniform float uInkK;
${COMMON}
float side(vec2 p){return uTwo<.5?-1.:dot(p-uKnife.xy,uKnife.zw);}
vec4 W(vec2 u,float s){return s>0.?vec4(texture(bW,u).rgb,texture(bA,u).r):vec4(texture(aW,u).rgb,texture(aA,u).r);}
vec3 R(vec2 u,float s){return s>0.?texture(bR,u).rgb:texture(aR,u).rgb;}
float tone(vec3 r,float body,float k){vec2 nn=r.rg*2.-1.;return clamp(r.b+(dot(nn,uLight)-dot(nn,vec2(-.58,.58)))*k*body,0.,1.);}
vec3 dye(vec3 c,vec2 u){if(uTint.a<=0.)return c;float m=texture(uM,u).r*uTint.a;float l=dot(c,vec3(.3,.59,.11));return mix(c,uTint.rgb*(.62+.55*l),m);}
float dens(vec2 u,float s,out vec2 tg,out float body){vec4 w=W(u,s);vec3 r=R(u,s);body=w.a;w.rgb=dye(w.rgb,u);vec2 nn=r.rg*2.-1.;float T=tone(r,body,.42);float l=dot(w.rgb,vec3(.3,.59,.11));
 tg=normalize(vec2(-nn.y,nn.x)+vec2(1e-4,2e-4));float dB=1.-smoothstep(0.,.86,T*(.70+.46*l));float dS=(1.-r.b)*.62;return mix(dS,dB,step(.5,body));}
void main(){vec2 p=v*uS,uv=v;float aa=.55/uD;float s=side(p);vec4 w=W(uv,s);vec3 r=R(uv,s);float L=s>0.?texture(bL,uv).r:texture(aL,uv).r;float body=smoothstep(.35,.65,w.a);w.rgb=dye(w.rgb,uv);
 vec2 ci=floor(p/uC);float ink=0.;float pk=smoothstep(0.,.72,uP);
 for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec2 c=ci+vec2(i,j);vec2 cc=(c+.5+(h2(c)-.5)*.62)*uC;vec2 cu=cc/uS;if(cu.x<0.||cu.y<0.||cu.x>1.||cu.y>1.)continue;vec2 tg;float b;float D=dens(cu,side(cc),tg,b);
  float keep=step(h(c+5.7),smoothstep(.03,.34,D))*step(h(c+91.3),pk*1.01-.005);float rad=uC*(.13+.47*pow(D,.95))*keep;float an=mix(1.,1.75,smoothstep(.12,.5,D)*b);vec2 e=p-cc;vec2 q=vec2(dot(e,tg)/an,dot(e,vec2(-tg.y,tg.x))*mix(1.,1.12,b));
  ink=max(ink,smoothstep(rad+aa,rad-aa,length(q))*step(.001,rad));}
 float T=tone(r,w.a,.30);float gr=fb(p*.05)*.5+fb(p*.55)*.5;float lum=dot(w.rgb,vec3(.3,.59,.11));float hi=smoothstep(.80,1.,T);
 float ws=(.90+.30*(gr-.5))*(1.-hi*.62*(.25+.75*lum));float pool=1.-smoothstep(.5,1.,s>0.?textureLod(bA,uv,3.5).r:textureLod(aA,uv,3.5).r);ws+=pool*.16;
 ws*=smoothstep(.0,.34,uP*1.5-.42-fb(p*.018+3.)*.62);
 vec3 pig=pow(max(w.rgb,vec3(.001)),vec3(.66));vec3 col=mix(PAPER,PAPER*pig*1.12,clamp(ws,0.,1.)*body);
 vec3 ic=mix(INK*1.25,mix(INK,w.rgb*.34,.72),body);col=mix(col,ic,ink*mix(.42,.80,body)*uInkK);
 float ln=smoothstep(.34,.95,L*(.80+.40*fb(p*.22)))*smoothstep(0.,.45,uP*1.25-fb(p*.03)*.5);col=mix(col,mix(INK,w.rgb*.25,.4),ln*.82);
 if(uTwo>.5){float bd=max(smoothstep(.3,.7,texture(aA,uv).r),smoothstep(.3,.7,texture(bA,uv).r));float k=abs(s);col=mix(col,INK,smoothstep(.55+aa,.55-aa,k)*bd*.85);col*=1.-.26*bd*smoothstep(9.,0.,s)*step(0.,s);}
 o=bare(min(col,PAPER*1.0));}`

// Molecules: spheres and rods ray-cast exactly into the same kind of maps, then engraved.
export const MOL_V = `#version 300 es
in vec2 a;in vec4 i0;in vec4 i1;in vec4 i2;uniform mat3 uM;uniform vec2 uE;uniform float uZ;out vec2 q;flat out vec3 A,B;flat out vec2 rad;flat out vec3 ca,cb;
vec3 unpack(float f){return vec3(floor(f/65536.),mod(floor(f/256.),256.),mod(f,256.))/255.;}
void main(){A=uM*i0.xyz*uZ;B=uM*i1.xyz*uZ;rad=vec2(i0.w,i1.w)*uZ;ca=unpack(i2.x);cb=unpack(i2.y);vec2 lo=min(A.xy-rad.x,B.xy-rad.y),hi=max(A.xy+rad.x,B.xy+rad.y);q=mix(lo,hi,a);gl_Position=vec4(q/uE,0.,1.);}`
export const MOL_F = `#version 300 es
precision highp float;in vec2 q;flat in vec3 A,B;flat in vec2 rad;flat in vec3 ca,cb;layout(location=0)out vec4 w;layout(location=1)out vec4 r;uniform float uFar;
void main(){float z;vec3 nn;vec3 c;if(distance(A,B)<1e-4){vec2 d=q-A.xy;float k=rad.x*rad.x-dot(d,d);if(k<0.)discard;z=A.z+sqrt(k);nn=vec3(d,z-A.z)/rad.x;c=ca;}
else{vec3 ax=B-A;float L=length(ax);ax/=L;float R=rad.x;vec3 oc=vec3(q,0.)-A;vec3 dz=vec3(0.,0.,1.);float da=dot(dz,ax),oa=dot(oc,ax);vec3 dp=dz-da*ax,op=oc-oa*ax;float a2=dot(dp,dp),b2=dot(dp,op),c2=dot(op,op)-R*R;float D=b2*b2-a2*c2;if(D<0.||a2<1e-6)discard;z=(-b2+sqrt(D))/a2;vec3 P=vec3(q,z);float t=dot(P-A,ax);if(t<0.||t>L)discard;nn=normalize(P-A-ax*t);c=t<L*.5?ca:cb;}
gl_FragDepth=.5-z/uFar*.5;float l=clamp(dot(nn,normalize(vec3(-.55,.6,.62))),0.,1.);float T=.26+.80*l;w=vec4(c,1.);r=vec4(nn.xy*.5+.5,clamp(T,0.,1.),.5+z/uFar*.5);}`
export const MOL_PRINT = `#version 300 es
precision highp float;in vec2 v;out vec4 o;uniform sampler2D uW,uR;uniform vec2 uS;uniform float uC,uD,uP,uN;
${COMMON}
float occ(vec2 u,float z){float s=0.;for(int i=0;i<8;i++){float a=float(i)*.785398;vec2 d=vec2(cos(a),sin(a))*(i%2==0?9.:18.)/uS;vec4 r=texture(uR,u+d);float dz=r.a-z;s+=smoothstep(.004,.05,dz)*(1.-smoothstep(.12,.4,dz));}return s/8.;}
void main(){vec2 p=v*uS;vec2 fv=vec2(v.x,1.-v.y);float aa=.55/uD;vec4 w=texture(uW,fv);vec4 r=texture(uR,fv);float body=w.a;vec2 px=1.15*uN/uS;
 float e=0.;for(int i=0;i<4;i++){vec2 d=i==0?vec2(px.x,0.):i==1?vec2(-px.x,0.):i==2?vec2(0.,px.y):vec2(0.,-px.y);vec4 k=texture(uR,fv+d);float ka=texture(uW,fv+d).a;e=max(e,max(abs(ka-w.a),step(.012,abs(k.a-r.a))*ka));}
 vec2 ci=floor(p/uC);float ink=0.;float sh=0.;
 for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec2 c=ci+vec2(i,j);vec2 cc=(c+.5+(h2(c)-.5)*.62)*uC;vec2 cu=cc/uS;cu.y=1.-cu.y;vec4 rw=texture(uW,cu),rr=texture(uR,cu);float D;vec2 tg=vec2(1.,0.);
  if(rw.a>.5){float T=rr.b*(1.-.62*occ(cu,rr.a));float l=dot(rw.rgb,vec3(.3,.59,.11));D=1.-smoothstep(0.,.92,T*(.72+.44*l));vec2 nn=rr.rg*2.-1.;tg=normalize(vec2(nn.y,nn.x)+1e-4);}
  else{float s=0.;for(int k=1;k<=4;k++){s+=textureLod(uW,cu+vec2(-1.,1.)*float(k)*5./uS,0.).a;}D=s/4.*.36;}
  float keep=step(h(c+5.7),smoothstep(.03,.34,D))*step(h(c+91.3),uP);float rad=uC*(.13+.47*pow(D,.95))*keep;vec2 ee=p-cc;vec2 q=vec2(dot(ee,tg)/mix(1.,1.5,rw.a),dot(ee,vec2(-tg.y,tg.x)));ink=max(ink,smoothstep(rad+aa,rad-aa,length(q))*step(.001,rad));}
 float gr=fb(p*.3);float hi=smoothstep(.86,1.,r.b);vec3 pig=pow(max(w.rgb,vec3(.001)),vec3(.66));vec3 col=mix(PAPER,PAPER*pig*1.12,body*(.92+.2*(gr-.5))*(1.-hi*.55)*uP);
 vec3 ic=mix(INK*1.25,mix(INK,w.rgb*.34,.6),body);col=mix(col,ic,ink*mix(.42,.78,body));col=mix(col,INK,smoothstep(.25,.8,e)*.88*uP);o=bare(col);}`
