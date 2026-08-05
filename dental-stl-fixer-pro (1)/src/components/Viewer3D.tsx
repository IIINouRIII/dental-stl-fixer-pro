import {
  forwardRef,
  useCallback,
  useEffect,
  useImperativeHandle,
  useRef,
} from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { STLLoader } from "three/examples/jsm/loaders/STLLoader.js";
import { colorForIndex } from "../lib/colors";
import type { AnalysisResponse } from "../types";

export interface ViewerApi {
  resetCamera: () => void;
  selectComponent: (index: number | null) => void;
  setWireframe: (on: boolean) => void;
  setTransparency: (on: boolean) => void;
}

interface Viewer3DProps {
  stlFile: File | null;
  resultStlUrl: string | null;
  analysis: AnalysisResponse | null;
  selectedIndex: number | null;
  onSelectComponent: (index: number | null) => void;
}

interface MeshEntry {
  mesh: THREE.Mesh;
  material: THREE.MeshStandardMaterial;
  index: number;
}

interface Slice {
  start: number;
  count: number;
}

const Viewer3D = forwardRef<ViewerApi, Viewer3DProps>(function Viewer3D(
  { stlFile, resultStlUrl, analysis, selectedIndex, onSelectComponent },
  ref
) {
  const containerRef = useRef<HTMLDivElement>(null);
  const rendererRef = useRef<THREE.WebGLRenderer | null>(null);
  const cameraRef = useRef<THREE.PerspectiveCamera | null>(null);
  const controlsRef = useRef<OrbitControls | null>(null);
  const groupRef = useRef<THREE.Group | null>(null);
  const entriesRef = useRef<MeshEntry[]>([]);
  const wireframeRef = useRef(false);
  const transparencyRef = useRef(false);
  const selectedRef = useRef<number | null>(null);
  const onSelectRef = useRef(onSelectComponent);
  onSelectRef.current = onSelectComponent;

  // ---- scene bootstrap (once) ----
  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0a0f1c);

    const camera = new THREE.PerspectiveCamera(
        50, container.clientWidth / Math.max(container.clientHeight, 1), 0.001, 10000
    );
    camera.position.set(0, 0, 10);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;

    scene.add(new THREE.HemisphereLight(0xbfd9ff, 0x0c1524, 1.1));
    const dir = new THREE.DirectionalLight(0xffffff, 1.7);
    dir.position.set(1, 2, 1.5);
    scene.add(dir);
    const rim = new THREE.DirectionalLight(0x22d3ee, 0.6);
    rim.position.set(-1.5, -0.5, -1);
    scene.add(rim);

    const grid = new THREE.GridHelper(20, 20, 0x1e3a4a, 0x141d2b);
    grid.position.y = -0.001;
    scene.add(grid);

    const group = new THREE.Group();
    scene.add(group);

    rendererRef.current = renderer;
    cameraRef.current = camera;
    controlsRef.current = controls;
    groupRef.current = group;

    const onResize = () => {
      const w = container.clientWidth;
      const h = container.clientHeight;
      if (!w || !h) return;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };
    const ro = new ResizeObserver(onResize);
    ro.observe(container);
    onResize();

    renderer.setAnimationLoop(() => {
      controls.update();
      renderer.render(scene, camera);
    });

    return () => {
      renderer.setAnimationLoop(null);
      ro.disconnect();
      controls.dispose();
      renderer.dispose();
      if (renderer.domElement.parentElement === container) {
        container.removeChild(renderer.domElement);
      }
      rendererRef.current = null;
      cameraRef.current = null;
      controlsRef.current = null;
      groupRef.current = null;
    };
  }, []);

  const clearGroup = useCallback(() => {
    const group = groupRef.current;
    if (!group) return;
    for (const child of [...group.children]) {
      group.remove(child);
      const mesh = child as THREE.Mesh;
      mesh.geometry?.dispose();
      const mat = mesh.material as THREE.MeshStandardMaterial | undefined;
      mat?.dispose();
    }
    entriesRef.current = [];
  }, []);

  const fitCamera = useCallback((group: THREE.Group) => {
    const camera = cameraRef.current;
    const controls = controlsRef.current;
    if (!camera || !controls) return;
    const box = new THREE.Box3().setFromObject(group);
    if (box.isEmpty()) return;
    const sphere = box.getBoundingSphere(new THREE.Sphere());
    const radius = Math.max(sphere.radius, 0.001);
    controls.target.copy(sphere.center);
    camera.position
      .copy(new THREE.Vector3(0.5, 0.5, 1.2))
      .normalize()
      .multiplyScalar(radius * 2.4)
      .add(sphere.center);
    camera.near = radius / 100;
    camera.far = radius * 100;
    camera.updateProjectionMatrix();
    controls.update();
  }, []);

  const applyMaterialState = useCallback(() => {
    const selected = selectedRef.current;
    const wire = wireframeRef.current;
    const xray = transparencyRef.current;
    for (const entry of entriesRef.current) {
      entry.material.wireframe = wire;
      if (xray) {
        entry.material.transparent = true;
        entry.material.opacity = 0.38;
        entry.material.depthWrite = false;
      } else {
        entry.material.transparent = false;
        entry.material.opacity = 1;
        entry.material.depthWrite = true;
      }
      const isSel = entry.index === selected;
      entry.material.emissive.copy(entry.material.color);
      entry.material.emissiveIntensity = isSel ? 0.55 : 0;
      entry.material.needsUpdate = true;
    }
  }, []);

  const buildMeshes = useCallback(
    (geometry: THREE.BufferGeometry, slices: Slice[]) => {
      clearGroup();
      const group = groupRef.current;
      if (!group) return;

      const effective: Slice[] =
        slices.length > 0
          ? slices
          : [{ start: 0, count: geometry.attributes.position.count / 3 }];

      effective.forEach((slice, i) => {
        const g = new THREE.BufferGeometry();
        const pos = geometry.attributes.position as THREE.BufferAttribute;
        const nor = geometry.attributes.normal as THREE.BufferAttribute;
        const p = new Float32Array(slice.count * 9);
        const n = new Float32Array(slice.count * 9);
        p.set(
          (pos.array as Float32Array).subarray(
            slice.start * 9, (slice.start + slice.count) * 9
          )
        );
        n.set(
          (nor.array as Float32Array).subarray(
            slice.start * 9, (slice.start + slice.count) * 9
          )
        );
        g.setAttribute("position", new THREE.BufferAttribute(p, 3));
        g.setAttribute("normal", new THREE.BufferAttribute(n, 3));
        g.computeBoundingBox();
        g.computeBoundingSphere();

        const material = new THREE.MeshStandardMaterial({
          color: new THREE.Color(colorForIndex(i)),
          flatShading: true,
          roughness: 0.5,
          metalness: 0.08,
        });
        const mesh = new THREE.Mesh(g, material);
        mesh.userData.componentIndex = i;
        group.add(mesh);
        entriesRef.current.push({ mesh, material, index: i });
      });

      fitCamera(group);
      applyMaterialState();
    },
    [clearGroup, fitCamera, applyMaterialState]
  );

  const loadArrayBuffer = useCallback(
    async (buffer: ArrayBuffer, slices: Slice[]) => {
      const geometry = new STLLoader().parse(buffer);
      buildMeshes(geometry, slices);
    },
    [buildMeshes]
  );

  // Load the original dropped file, sliced per component.
  useEffect(() => {
    if (!stlFile || resultStlUrl) return;
    let cancelled = false;
    stlFile
      .arrayBuffer()
      .then((buf) => {
        if (cancelled) return;
        const comps: Slice[] = (analysis?.components ?? []).map((c) => ({
          start: c.triangle_start,
          count: c.triangle_count,
        }));
        return loadArrayBuffer(buf, comps);
      })
      .catch(() => {
        if (!cancelled) clearGroup();
      });
    return () => {
      cancelled = true;
    };
  }, [stlFile, resultStlUrl, analysis, loadArrayBuffer, clearGroup]);

  // Load the merged / repaired result.
  useEffect(() => {
    if (!resultStlUrl) return;
    let cancelled = false;
    fetch(resultStlUrl)
      .then((r) => {
        if (!r.ok) throw new Error("failed to load result");
        return r.arrayBuffer();
      })
      .then((buf) => {
        if (!cancelled) loadArrayBuffer(buf, []);
      })
      .catch(() => {
        if (!cancelled) clearGroup();
      });
    return () => {
      cancelled = true;
    };
  }, [resultStlUrl, loadArrayBuffer, clearGroup]);

  // Highlight selection coming from the list panel.
  useEffect(() => {
    if (selectedRef.current === selectedIndex) return;
    selectedRef.current = selectedIndex;
    applyMaterialState();
  }, [selectedIndex, applyMaterialState]);

  // Click-to-select via raycasting.
  useEffect(() => {
    const renderer = rendererRef.current;
    const camera = cameraRef.current;
    if (!renderer || !camera) return;
    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();

    const onPointerDown = (e: PointerEvent) => {
      const rect = renderer.domElement.getBoundingClientRect();
      pointer.x = ((e.clientX - rect.left) / Math.max(rect.width, 1)) * 2 - 1;
      pointer.y = -((e.clientY - rect.top) / Math.max(rect.height, 1)) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const meshes = entriesRef.current.map((en) => en.mesh);
      const hits = raycaster.intersectObjects(meshes, false);
      const index = hits.length
        ? (hits[0].object.userData.componentIndex as number)
        : null;
      onSelectRef.current(index);
    };

    renderer.domElement.addEventListener("pointerdown", onPointerDown);
    return () =>
      renderer.domElement.removeEventListener("pointerdown", onPointerDown);
  }, []);

  useImperativeHandle(ref, () => ({
    resetCamera: () => {
      if (groupRef.current) fitCamera(groupRef.current);
    },
    selectComponent: (index: number | null) => {
      selectedRef.current = index;
      applyMaterialState();
    },
    setWireframe: (on: boolean) => {
      wireframeRef.current = on;
      applyMaterialState();
    },
    setTransparency: (on: boolean) => {
      transparencyRef.current = on;
      applyMaterialState();
    },
  }));

  return <div ref={containerRef} className="h-full w-full" />;
});

export default Viewer3D;
