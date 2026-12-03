import * as T from "three";

export function disposeTree(root: T.Object3D) {
  const geometries = new Set<T.BufferGeometry>();
  const materials = new Set<T.Material>();
  const textures = new Set<T.Texture>();
  root.traverse(node => {
    if (node instanceof T.InstancedMesh) node.dispose();
    if (node instanceof T.Mesh || node instanceof T.Line || node instanceof T.Points) {
      geometries.add(node.geometry);
    }
    if (node instanceof T.Mesh || node instanceof T.Line || node instanceof T.Points || node instanceof T.Sprite) {
      for (const material of Array.isArray(node.material) ? node.material : [node.material]) {
        materials.add(material);
        if ("map" in material && material.map instanceof T.Texture) textures.add(material.map);
      }
    }
  });
  for (const texture of textures) texture.dispose();
  for (const material of materials) material.dispose();
  for (const geometry of geometries) geometry.dispose();
}
