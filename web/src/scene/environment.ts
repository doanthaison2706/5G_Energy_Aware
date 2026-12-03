import * as T from "three";
import type { Position } from "../../contract/frame.ts";
import { toWorld } from "../coordinates.ts";
import { concourseLayout, type Prop } from "./environment-layout.ts";
import type { Theme } from "./options.ts";

const PALETTE = {
  light: { base: 0xb7bdbe, trim: 0xe0e3e0, column: 0xeaece9, glass: 0xaabdc7, light: 0xf5f2e3, bench: 0x798995, wood: 0xb8a694, metal: 0x9caab0 },
  dark: { base: 0x48515e, trim: 0x526476, column: 0x788895, glass: 0x647b96, light: 0xe6ecf8, bench: 0x596c81, wood: 0x786a61, metal: 0x617284 },
};

function tileTexture(theme: Theme, [w, d]: Position) {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 384;
  const ctx = canvas.getContext("2d")!;
  const dark = theme === "dark";
  const stones = dark ? ["#494d55", "#454a51", "#4c5158", "#464b54"]
    : ["#e3e5df", "#e0e2dc", "#e6e7e2", "#dfe1dc"];
  let state = 408;
  const random = () => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 2 ** 32;
  };
  ctx.fillStyle = dark ? "#393f48" : "#b9c1bf";
  ctx.fillRect(0, 0, 384, 384);
  for (let i = 0; i < 16; i++) {
    ctx.fillStyle = stones[Math.floor(random() * stones.length)];
    ctx.fillRect(i % 4 * 96 + 1, Math.floor(i / 4) * 96 + 1, 94, 94);
  }
  for (let i = 0; i < 7800; i++) {
    ctx.fillStyle = i % 3 ? "rgba(83,104,108,.10)" : "rgba(255,255,255,.17)";
    ctx.fillRect(random() * 384, random() * 384, 0.6 + random() * 1.3, 0.7);
  }
  const texture = new T.CanvasTexture(canvas);
  texture.colorSpace = T.SRGBColorSpace;
  texture.wrapS = texture.wrapT = T.RepeatWrapping;
  texture.repeat.set(w / 8, d / 8);
  texture.anisotropy = 4;
  return texture;
}

export function createEnvironment(room: Position) {
  const root = new T.Group();
  const exterior = new T.Group();
  root.add(exterior);
  const [w, d] = room;
  const textures = { light: tileTexture("light", room), dark: tileTexture("dark", room) };
  const floorMaterial = new T.MeshStandardMaterial({ map: textures.light, roughness: 0.87 });
  const floor = new T.Mesh(new T.PlaneGeometry(w, d), floorMaterial);
  floor.rotation.x = -Math.PI / 2;
  floor.position.set(...toWorld([w / 2, d / 2, 0]));
  floor.receiveShadow = true;
  root.add(floor);

  const surfaces = Object.keys(PALETTE.light) as Prop["surface"][];
  const panels = new Map(surfaces.map(surface => [surface, new T.MeshStandardMaterial({
    color: PALETTE.light[surface],
    roughness: surface === "metal" ? 0.51 : 0.77,
    metalness: surface === "metal" ? 0.22 : 0,
    transparent: surface === "glass",
    opacity: surface === "glass" ? 0.24 : 1,
    depthWrite: surface !== "glass",
    emissive: surface === "light" ? 0xfff3d8 : 0,
    emissiveIntensity: 0.18,
  })]));
  const box = new T.BoxGeometry();
  const matrix = new T.Object3D();
  for (const [props, target] of [[concourseLayout(room), root], [concourseLayout(room, true), exterior]] as const) {
    for (const surface of surfaces) {
      const group = props.filter(prop => prop.surface === surface);
      if (group.length === 0) continue;
      const mesh = new T.InstancedMesh(box, panels.get(surface)!, group.length);
      group.forEach(({ pos, size }, index) => {
        matrix.position.set(...pos);
        matrix.scale.set(...size);
        matrix.updateMatrix();
        mesh.setMatrixAt(index, matrix.matrix);
      });
      mesh.castShadow = ["column", "bench", "wood"].includes(surface);
      mesh.receiveShadow = surface !== "glass";
      target.add(mesh);
    }
  }
  return {
    root,
    apply(theme: Theme, shell: boolean) {
      exterior.visible = shell;
      floorMaterial.map = textures[theme];
      for (const [name, material] of panels) material.color.setHex(PALETTE[theme][name]);
    },
    dispose() {
      textures.light.dispose();
      textures.dark.dispose();
    },
  };
}
