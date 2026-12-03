import * as T from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { ShaderPass } from "three/addons/postprocessing/ShaderPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { BLOOM_LAYER } from "./network.ts";

export function createBloom(renderer: T.WebGLRenderer, scene: T.Scene, camera: T.PerspectiveCamera) {
  const glow = new EffectComposer(renderer);
  glow.renderToScreen = false;
  glow.setPixelRatio(1);
  glow.addPass(new RenderPass(scene, camera));
  const bloom = new UnrealBloomPass(new T.Vector2(256, 256), 0.65, 0.37, 0.09);
  glow.addPass(bloom);

  const composite = new EffectComposer(renderer);
  composite.addPass(new RenderPass(scene, camera));
  const blend = new ShaderPass({
    uniforms: { tDiffuse: { value: null }, glow: { value: null } },
    vertexShader: `varying vec2 coords;
      void main() { coords = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
    fragmentShader: `uniform sampler2D tDiffuse;
      uniform sampler2D glow;
      varying vec2 coords;
      void main() {
        vec4 base = texture2D(tDiffuse, coords);
        gl_FragColor = vec4(base.rgb + texture2D(glow, coords).rgb * 0.72, base.a);
      }`,
  });
  composite.addPass(blend);
  const output = new OutputPass();
  composite.addPass(output);
  const black = new T.Color(0x000000);

  return {
    resize(width: number, height: number) {
      glow.setSize(Math.max(1, width / 2), Math.max(1, height / 2));
      composite.setPixelRatio(renderer.getPixelRatio());
      composite.setSize(width, height);
    },
    render() {
      const background = scene.background;
      const mask = camera.layers.mask;
      const shadow = renderer.shadowMap.enabled;
      try {
        scene.background = black;
        camera.layers.set(BLOOM_LAYER);
        renderer.shadowMap.enabled = false;
        glow.render();
      } finally {
        camera.layers.mask = mask;
        scene.background = background;
        renderer.shadowMap.enabled = shadow;
      }
      blend.uniforms.glow.value = glow.readBuffer.texture;
      composite.render();
    },
    dispose() {
      bloom.dispose();
      blend.dispose();
      output.dispose();
      glow.dispose();
      composite.dispose();
    },
  };
}
