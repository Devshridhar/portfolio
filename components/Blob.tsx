"use client";
import { useEffect, useRef } from "react";
import gsap from "gsap";
import type { BlobMode } from "./bus";
import { onIntroDone, reducedMotion, say } from "./bus";

const VERT = `#version 300 es
in vec2 p; void main(){ gl_Position = vec4(p,0.,1.); }`;

// Ray-marched liquid chrome: a sphere warped by layered sine fields,
// lit only by reflections of a procedural studio (soft boxes + a mint rim).
const FRAG = `#version 300 es
precision highp float;
uniform vec2 uRes; uniform float uTime, uTalk; uniform vec2 uMouse;
out vec4 o;
float map(vec3 p){
  float t = uTime*.55;
  float n = sin(p.x*2.9+t)*sin(p.y*2.6+t*1.3)*sin(p.z*3.1+t*.8);
  n += .55*sin(p.x*5.7-t*1.6)*sin(p.y*6.1+t*.9)*sin(p.z*5.3+t*1.2);
  n += uTalk*.6*sin(p.y*9.+t*9.)*sin(p.x*8.-t*7.);
  vec3 m = vec3(uMouse*1.1, .9);
  float pull = exp(-3.5*dot(p-m,p-m));
  return (length(p) - 1. - n*(.085+uTalk*.06) - pull*.22) * .55;
}
vec3 nrm(vec3 p){ vec2 e=vec2(.002,0.);
  return normalize(vec3(map(p+e.xyy)-map(p-e.xyy),map(p+e.yxy)-map(p-e.yxy),map(p+e.yyx)-map(p-e.yyx))); }
vec3 env(vec3 r){
  vec3 c = mix(vec3(.16,.2,.2), vec3(.55,.6,.6), smoothstep(-.6,.8,r.y));   // grey studio sweep
  c += vec3(1.7)*smoothstep(.45,.85,r.y);                                    // big overhead soft box
  c += vec3(1.3)*smoothstep(.12,0.,abs(r.x-.62))*smoothstep(-.6,.7,r.y);     // tall strip, right
  c += vec3(.9)*smoothstep(.1,0.,abs(r.x+.7))*smoothstep(-.2,.7,r.y);       // tall strip, left
  c += vec3(.35,.72,1.)*1.1*smoothstep(.55,1.,-r.x)*smoothstep(.3,-.5,r.y);  // blue bounce (light rings)
  c *= mix(.22,1.,smoothstep(-.85,-.05,r.y));                                // dark floor
  return c;
}
void main(){
  vec2 uv = (gl_FragCoord.xy*2.-uRes)/uRes.y;
  vec3 ro = vec3(0,0,3.3), rd = normalize(vec3(uv*.82,-1.4));
  float t=0., d; bool hit=false;
  for(int i=0;i<90;i++){ d=map(ro+rd*t); if(d<.0015){hit=true;break;} t+=d; if(t>6.) break; }
  if(!hit){ o=vec4(0); return; }
  vec3 p=ro+rd*t, n=nrm(p), r=reflect(rd,n);
  float f = pow(1.-max(dot(-rd,n),0.),3.);
  vec3 c = env(r)*(.62+.6*f) + vec3(.02,.04,.04);
  c = c/(1.+c*.35);                     // soft tonemap
  o = vec4(pow(c,vec3(.95)),1.);
}`;

export default function Blob() {
  const wrap = useRef<HTMLButtonElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const cv = canvas.current!, el = wrap.current!;
    const gl = cv.getContext("webgl2", { premultipliedAlpha: false, antialias: false });
    if (!gl) { el.classList.add("no-gl"); return; }
    const sh = (type: number, src: string) => {
      const s = gl.createShader(type)!; gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) console.error(gl.getShaderInfoLog(s));
      return s;
    };
    const prog = gl.createProgram()!;
    gl.attachShader(prog, sh(gl.VERTEX_SHADER, VERT));
    gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FRAG));
    gl.linkProgram(prog); gl.useProgram(prog);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(prog, "p");
    gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    const u = (n: string) => gl.getUniformLocation(prog, n);
    const uRes = u("uRes"), uTime = u("uTime"), uTalk = u("uTalk"), uMouse = u("uMouse");

    const state = { talk: 0, mx: 0, my: 0, tx: 0, ty: 0, mode: "dock" as BlobMode };
    const still = reducedMotion();

    // Render at the size the blob is drawn, so the docked blob stays cheap.
    const fit = () => {
      // offsetWidth ignores the pop-in scale, so the canvas never renders tiny.
      const dpr = Math.min(devicePixelRatio, 1.5);
      cv.width = Math.max(2, Math.round(el.offsetWidth * dpr)); cv.height = Math.max(2, Math.round(el.offsetHeight * dpr));
      gl.viewport(0, 0, cv.width, cv.height);
    };

    // Hero: big and centred. Dock: small, bottom-right, where it talks.
    const place = (mode: BlobMode, instant = false) => {
      state.mode = mode;
      el.dataset.mode = mode;
      const hero = Math.min(window.innerWidth * 0.62, window.innerHeight * 0.7, 640);
      const dock = window.innerWidth < 640 ? 76 : 112;
      const size = mode === "hero" ? hero : dock;
      const x = mode === "hero" ? (window.innerWidth - size) / 2 : window.innerWidth - size - 24;
      const y = mode === "hero" ? (window.innerHeight - size) / 2 - window.innerHeight * 0.04 : window.innerHeight - size - 24;
      gsap.to(el, {
        x, y, width: size, height: size, duration: instant || still ? 0 : 1.1, ease: "expo.inOut",
        onComplete: fit,
      });
    };
    place("dock", true);
    fit();
    gsap.set(el, { scale: 0 });
    const offIntro = onIntroDone(() => {
      gsap.to(el, { scale: 1, duration: still ? 0 : 1.6, ease: "elastic.out(1, 0.45)", delay: 0.2 });
      setTimeout(() => say("Hi! I'm the guide of this museum. Click me and ask me anything about Devshri."), still ? 0 : 900);
    });

    const onMode = (e: Event) => place((e as CustomEvent<BlobMode>).detail);
    const onSay = () => { state.talk = 1; };
    const onMove = (e: PointerEvent) => {
      const r = el.getBoundingClientRect();
      state.tx = Math.max(-1.4, Math.min(1.4, ((e.clientX - r.left) / r.width) * 2 - 1));
      state.ty = Math.max(-1.4, Math.min(1.4, -(((e.clientY - r.top) / r.height) * 2 - 1)));
    };
    const onResize = () => place(state.mode, true);
    window.addEventListener("blob:mode", onMode);
    window.addEventListener("guide:say", onSay);
    window.addEventListener("guide:talking", onSay);
    window.addEventListener("pointermove", onMove);
    window.addEventListener("resize", onResize);

    let raf = 0, visible = true;
    const t0 = performance.now();
    const frame = () => {
      raf = requestAnimationFrame(frame);
      if (!visible) return;
      state.talk *= 0.985;
      state.mx += (state.tx - state.mx) * 0.06; state.my += (state.ty - state.my) * 0.06;
      gl.uniform2f(uRes, cv.width, cv.height);
      gl.uniform1f(uTime, still ? 2 : (performance.now() - t0) / 1000);
      gl.uniform1f(uTalk, state.talk);
      gl.uniform2f(uMouse, state.mx, state.my);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    };
    frame();
    const onVis = () => { visible = !document.hidden; };
    document.addEventListener("visibilitychange", onVis);

    return () => {
      cancelAnimationFrame(raf);
      offIntro();
      window.removeEventListener("blob:mode", onMode);
      window.removeEventListener("guide:say", onSay);
      window.removeEventListener("guide:talking", onSay);
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("resize", onResize);
      document.removeEventListener("visibilitychange", onVis);
    };
  }, []);

  return (
    <button
      ref={wrap}
      className="blob"
      aria-label="Ask the guide about Devshri"
      onClick={() => window.dispatchEvent(new CustomEvent("guide:open"))}
    >
      <canvas ref={canvas} />
    </button>
  );
}
