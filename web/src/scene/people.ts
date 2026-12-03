import * as T from "three";
import type { SceneFrame } from "../project-frame.ts";
import { disposeTree } from "./resources.ts";

type Ue = SceneFrame["ues"][number];
const COATS = [0x485f6d, 0x627074, 0x77665a, 0x566d65, 0x556780, 0x6b6680, 0x766c62];
const SKIN = [0xc3977a, 0xccad93, 0x856553, 0xad8066];

export function createPeople(parent: T.Group) {
  const rig = new T.Group();
  parent.add(rig);
  let capacity = 0;
  let meshes: ReturnType<typeof makeMeshes>;
  const pivot = new T.Object3D();
  const part = new T.Object3D();
  const matrix = new T.Matrix4();
  const tint = new T.Color();
  const headings = new Map<number, number>();
  let previous = new Map<number, Ue>();

  function makeMeshes(count: number) {
    const person = new T.MeshStandardMaterial({ roughness: 0.88, flatShading: true });
    function instantiate(geometry: T.BufferGeometry, instances: number, material: T.Material = person) {
      const mesh = new T.InstancedMesh(geometry, material, instances);
      mesh.instanceMatrix.setUsage(T.DynamicDrawUsage);
      mesh.frustumCulled = false;
      rig.add(mesh);
      return mesh;
    }
    return {
      torso: instantiate(new T.CylinderGeometry(0.24, 0.16, 0.55, 6), count),
      head: instantiate(new T.IcosahedronGeometry(0.16, 0), count),
      legs: instantiate(new T.BoxGeometry(0.145, 0.57, 0.165), count * 2),
      signals: instantiate(new T.OctahedronGeometry(0.18), count, new T.MeshBasicMaterial()),
      drops: instantiate(new T.RingGeometry(0.76, 1, 20).rotateX(-Math.PI / 2), count,
        new T.MeshBasicMaterial({ color: 0xe83f50, transparent: true, opacity: 0.86, depthWrite: false })),
      contact: instantiate(new T.CircleGeometry(0.28, 12).rotateX(-Math.PI / 2), count,
        new T.MeshBasicMaterial({ color: 0x313c45, transparent: true, opacity: 0.18, depthWrite: false })),
    };
  }

  function pose(mesh: T.InstancedMesh, i: number, x: number, y: number, z: number,
    pitch = 0, size = 1) {
    part.position.set(x, y, z);
    part.rotation.set(pitch, 0, 0);
    part.scale.setScalar(size);
    part.updateMatrix();
    mesh.setMatrixAt(i, matrix.multiplyMatrices(pivot.matrix, part.matrix));
  }

  return {
    apply(frame: SceneFrame, reset: boolean) {
      if (reset) {
        previous.clear();
        headings.clear();
      }
      if (!meshes || frame.ues.length > capacity) {
        disposeTree(rig);
        rig.clear();
        capacity = Math.max(frame.ues.length, 1);
        meshes = makeMeshes(capacity);
      }
      let signal = 0;
      let drop = 0;
      frame.ues.forEach((ue, i) => {
        const [x, y, z] = ue.pos;
        const before = previous.get(ue.id);
        const dx = before ? x - before.pos[0] : 0;
        const dz = before ? z - before.pos[2] : 0;
        const moving = dx * dx + dz * dz > 1e-7;
        if (moving) headings.set(ue.id, Math.atan2(dx, dz));
        pivot.position.set(x, Math.max(0, y - 1.17), z);
        pivot.rotation.y = headings.get(ue.id) ?? 0;
        pivot.updateMatrix();
        const walk = moving && !ue.dropped ? Math.sin(frame.t * 9 + ue.id * 2) * 0.42 : 0;
        pose(meshes.torso, i, 0, 0.94, 0);
        pose(meshes.head, i, 0, 1.38, 0);
        pose(meshes.legs, i * 2, -0.10, 0.33, Math.sin(walk) * -0.14, walk);
        pose(meshes.legs, i * 2 + 1, 0.10, 0.33, Math.sin(walk) * 0.14, -walk);
        pose(meshes.contact, i, 0, 0.027, 0);
        meshes.torso.setColorAt(i, tint.setHex(COATS[ue.id % COATS.length]));
        meshes.head.setColorAt(i, tint.setHex(SKIN[ue.id % SKIN.length]));
        meshes.legs.setColorAt(i * 2, tint.setHex(0x404a59));
        meshes.legs.setColorAt(i * 2 + 1, tint);
        if (ue.serving < 0 || ue.rlf || ue.ho_flash || ue.dropped) {
          pose(meshes.signals, signal, 0, 1.79, 0, 0, ue.dropped ? 1.4 : 1);
          meshes.signals.setColorAt(signal++, tint.setHex(ue.color));
        }
        if (ue.dropped) pose(meshes.drops, drop++, 0, 0.059, 0, 0, 0.9);
      });
      meshes.torso.count = meshes.head.count = meshes.contact.count = frame.ues.length;
      meshes.legs.count = frame.ues.length * 2;
      meshes.signals.count = signal;
      meshes.drops.count = drop;
      for (const mesh of Object.values(meshes)) {
        mesh.instanceMatrix.needsUpdate = true;
        if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
      }
      previous = new Map(frame.ues.map(ue => [ue.id, ue]));
      for (const id of headings.keys()) if (!previous.has(id)) headings.delete(id);
    },
  };
}
