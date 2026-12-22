// GLSL for the parts of the world that Blender doesn't bake.
const noise = `
float h21(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
 return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); }`;

// One sky for the dome and the haze, so towers fade into exactly what is behind them.
export const skyFn = `${noise}
uniform float uT, uPower;
vec3 skyAt(vec3 d){ // a graphite night, a little lighter where the city's lamps reach it
 float y=max(d.y,-.12);
 vec3 lo=vec3(.043,.058,.070), mid=vec3(.013,.018,.023), hi=vec3(.0035,.0052,.0072);
 vec3 c=mix(lo,mid,smoothstep(-.04,.24,y)); c=mix(c,hi,smoothstep(.16,.8,y));
 return c*mix(.25,1.,uPower); }`;

export const skyVert = `varying vec3 vD; void main(){ vD=position; vec4 p=projectionMatrix*mat4(mat3(viewMatrix))*vec4(position,1.); gl_Position=p.xyww; }`;
export const skyFrag = `varying vec3 vD; ${skyFn}
void main(){ vec3 d=normalize(vD); vec3 c=skyAt(d);
 if(d.y>.01){ // low cloud, lit from underneath
  vec2 u=d.xz/(d.y+.16)*1.1+vec2(uT*.005,uT*.0015); vec2 w=vec2(vn(u*.9+3.),vn(u*.9+17.))*1.6; u+=w;
  float n=vn(u)*.5+vn(u*2.1)*.26+vn(u*4.3)*.14+vn(u*8.7)*.07+vn(u*17.)*.03;
  c+=smoothstep(.40,.86,n)*mix(vec3(.030,.037,.043),vec3(.052,.041,.034),vn(u*.35))*exp(-d.y*2.2)*mix(.25,1.,uPower); }
 gl_FragColor=vec4(c,1.); 
#include <tonemapping_fragment>
#include <colorspace_fragment>
}`;

// During the opening each piece flies from aFrom.xyz to its place, starting at aFrom.w seconds.
const fly = `attribute vec4 aFrom; uniform float uBuild; vec3 fly(vec3 w){ float k=1.-clamp((uBuild-aFrom.w)/1.25,0.,1.); return w+aFrom.xyz*k*k*k; }`;
const hide = `if(uBuild<aFrom.w) gl_Position=vec4(2.,2.,2.,1.);`;

const fog = `float fogK(float dist){ return 1.-exp(-pow(max(0.,dist-18.)*uFog,1.35)); }`; // clear air inside a room

export const matteVert = `${fly} varying vec2 vUv; varying vec3 vW; void main(){ vUv=uv; vec4 w=modelMatrix*vec4(position,1.); w.xyz=fly(w.xyz); vW=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; ${hide} }`;
export const matteFrag = `uniform sampler2D uL; uniform float uFog,uOn,uGain; varying vec2 vUv; varying vec3 vW; ${skyFn} ${fog}
void main(){ vec3 c=pow(texture2D(uL,vUv).rgb,vec3(3.2))*8.*uGain*mix(.12,1.,uOn); // the light Blender baked, see RANGE and CURVE in art/bake.py
 float m=max(c.r,max(c.g,c.b)); if(m>1.2) c*=(1.2+.5*(1.-exp(1.2-m)))/m; // stays below the bloom threshold, so only lamps glow
 vec3 v=vW-cameraPosition; c=mix(c,skyAt(normalize(v)),fogK(length(v)));
 gl_FragColor=vec4(c,1.);
#include <tonemapping_fragment>
#include <colorspace_fragment>
}`;

export const glowVert = `${fly} attribute vec3 color; varying vec3 vC,vW; void main(){ vC=color; vec4 w=modelMatrix*vec4(position,1.); w.xyz=fly(w.xyz); vW=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; ${hide} }`;
export const glowFrag = `uniform float uFog,uOn,uGain,uFlick; varying vec3 vC,vW; ${skyFn} ${fog}
void main(){ float cell=h21(floor(vW.xz*.4)+floor(vW.y*.35)); 
 float f=mix(1., step(.06,fract(sin(floor(uT*9.)+cell*91.)*4375.)) , uFlick*step(.965,cell));
 vec3 c=vC*uGain*f*uOn; vec3 v=vW-cameraPosition; c=mix(c,skyAt(normalize(v)),fogK(length(v))*.8);
 gl_FragColor=vec4(c,1.);
#include <tonemapping_fragment>
#include <colorspace_fragment>
}`;

// The rendered skyline. A few rooms switch their light on or off as you watch, and red mast lamps blink.
export const skylineFrag = `uniform sampler2D uMap; uniform vec2 uSize; varying vec2 vUv; ${skyFn}
void main(){ vec4 t=texture2D(uMap,vUv); vec3 c=t.rgb*3.; float l=dot(c,vec3(.33));
 float id=h21(floor(vUv*uSize*(4096./uSize.x)/vec2(9.,11.)));
 c*=1.-smoothstep(.12,.4,l)*step(.93,id)*step(.5,fract(uT*.05*(.4+id)+id*37.))*.8;
 c*=1.-step(c.g*3.,c.r)*step(.25,c.r)*step(.5,fract(uT*.45+floor(vUv.x*40.)*.37))*.85;
 gl_FragColor=vec4(c*mix(.25,1.,uPower),t.a);
#include <tonemapping_fragment>
#include <colorspace_fragment>
}`;

// Billboards: a poster with scan lines, a slow roll and the odd glitch.
export const adVert = `varying vec2 vUv; varying vec3 vW; void main(){ vUv=uv; vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }`;
export const adFrag = `uniform sampler2D uMap; uniform float uFog,uGain,uSeed,uLines,uOn; varying vec2 vUv; varying vec3 vW; ${skyFn} ${fog}
void main(){ vec2 u=vUv; float beat=step(0.,uSeed)*step(.93,h21(vec2(floor(uT*3.+uSeed*7.),uSeed)));
 float band=floor(u.y*14.); u.x+=beat*(h21(vec2(band,floor(uT*18.)))-.5)*.09*step(.6,h21(vec2(band,uSeed+floor(uT*9.))));
 vec3 c=vec3(texture2D(uMap,u+vec2(beat*.012,0.)).r,texture2D(uMap,u).g,texture2D(uMap,u-vec2(beat*.012,0.)).b);
 float l=mix(1.,.80+.2*sin(vUv.y*uLines),smoothstep(1.4,.5,fwidth(vUv.y*uLines)));
 c*=l*(1.+.25*step(0.,uSeed)*smoothstep(.06,0.,abs(fract(vUv.y-uT*.07+uSeed)-.5)))*uGain*uOn;
 vec3 v=vW-cameraPosition; c=mix(c,skyAt(normalize(v)),fogK(length(v))*.75);
 gl_FragColor=vec4(c,1.);
#include <tonemapping_fragment>
#include <colorspace_fragment>
}`;

export const rainVert = `attribute vec4 seed; uniform float uT; uniform vec3 uCam; varying float vA;
void main(){ vec3 box=vec3(34.,26.,34.); float sp=mix(20.,30.,seed.w);
 vec3 p=vec3(seed.x*box.x, seed.y*box.y-uT*sp, seed.z*box.z); p=mod(p-uCam+box*.5,box)-box*.5+uCam; 
 p.y+=position.y*mix(.45,.95,seed.w); p.x+=position.y*.05;
 vec4 v=viewMatrix*vec4(p,1.); float d=-v.z; vA=smoothstep(1.5,5.,d)*smoothstep(17.,9.,d)*mix(.25,1.,seed.w);
 gl_Position=projectionMatrix*v; }`;
export const rainFrag = `uniform float uA; varying float vA; void main(){ gl_FragColor=vec4(vec3(.62,.82,.95),vA*uA); }`;

export const holoVert = `varying vec3 vN,vV,vW; void main(){ vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; vN=normalize(mat3(modelMatrix)*normal); vV=normalize(cameraPosition-w.xyz); gl_Position=projectionMatrix*viewMatrix*w; }`;
export const holoFrag = `uniform float uT,uOn; uniform vec3 uC; varying vec3 vN,vV,vW;
void main(){ float f=pow(max(0.,1.-abs(dot(normalize(vN),normalize(vV)))),1.6); float s=.6+.4*sin(vW.y*46.-uT*5.); gl_FragColor=vec4(uC*(f*1.5+.18)*s*uOn, (f*.8+.12)*uOn); }`;

export const beamVert = `varying vec2 vUv; varying vec3 vN,vV; void main(){ vUv=uv; vec4 w=modelMatrix*vec4(position,1.); vN=normalize(mat3(modelMatrix)*normal); vV=normalize(cameraPosition-w.xyz); gl_Position=projectionMatrix*viewMatrix*w; }`;
export const beamFrag = `uniform vec3 uC; uniform float uA; varying vec2 vUv; varying vec3 vN,vV; void main(){ float e=pow(abs(dot(normalize(vN),normalize(vV))),2.2); gl_FragColor=vec4(uC,e*pow(max(0.,vUv.y),1.8)*uA); }`;


// The ring over the museum: the android temple light, building sized. One plane holds the band, its segments and the haze around it.
export const ringFrag = `varying vec2 vUv; uniform float uT,uOn; uniform vec3 uC; ${noise}
void main(){ vec2 p=(vUv-.5)*2.; float r=length(p), a=atan(p.y,p.x)/6.2832+.5;
 float aa=fwidth(r);
 float band=smoothstep(.022+aa,.022,abs(r-.62));
 float turn=fract(a+uT*.035), seg=fract(turn*36.), bright=mix(.35,1.,pow(max(0.,1.-turn),1.6));
 float ticks=smoothstep(.012+aa,.012,abs(r-.555))*step(.18,seg)*step(.4,h21(vec2(floor(turn*36.),3.)));
 float outer=smoothstep(.004+aa,.004,abs(r-.69));
 float haze=exp(-abs(r-.62)*7.5)*.34+exp(-r*2.6)*.10;
 haze*=smoothstep(1.,.72,r);
 vec3 c=mix(uC,vec3(1.),.45)*band*2.6*bright+uC*(ticks*1.7+outer*.8+haze);
 gl_FragColor=vec4(c*uOn,1.); }`;

// Film grade: deeper blacks, cool shadows, darker corners, fine grain.
export const gradeFrag = `varying vec2 vUv; uniform sampler2D tDiffuse; uniform float uT; ${noise}
void main(){ vec3 c=texture2D(tDiffuse,vUv).rgb;
 c=mix(c,c*c*(3.-2.*c),.55); float l=dot(c,vec3(.3,.59,.11));
 c=mix(vec3(l),c,1.14); c+=vec3(-.006,.002,.010)*(1.-l);
 vec2 q=vUv-.5; c*=1.-smoothstep(.32,.95,length(q*vec2(1.05,1.)))*.55;
 c+=(h21(vUv*vec2(1731.,977.)+fract(uT)*61.)-.5)*.03*(1.-l*.6);
 gl_FragColor=vec4(max(c,0.),1.); }`;
export const planeVert = `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`;
