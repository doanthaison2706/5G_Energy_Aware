"use client";

import { memo, useCallback, useEffect, useRef, useState } from "react";
import { ROOM } from "../indoor.ts";
import type { SceneFrame } from "../project-frame.ts";
import { createScene } from "../scene/index.ts";
import type { ObjectRef, SceneOptions } from "../scene/options.ts";
import { cellName, type Messages } from "./i18n.ts";

export interface ViewportProps {
  title: string;
  subtitle: string;
  frame: SceneFrame;
  options: SceneOptions;
  revision: number;
  t: Messages;
}

const CameraMenu = memo(function CameraMenu({ cells, ues, value, t, move }: {
  cells: string; ues: string; value: string; t: Messages; move: (value: string) => void;
}) {
  return <select className="plain camera-menu" aria-label={t.camera} value={value}
    onChange={event => move(event.target.value)}>
    <option value="">{t.overview}</option>
    <optgroup label={t.cellFocus}>{cells.split(",").filter(Boolean).map(id =>
      <option key={id} value={`cell:${id}`}>{cellName(+id, t)}</option>
    )}</optgroup>
    <optgroup label={t.ueFocus}>{ues.split(",").filter(Boolean).map(id =>
      <option key={id} value={`ue:${id}`}>{t.ue} {id}</option>
    )}</optgroup>
  </select>;
});

function Detail({ selected, frame, t, close, focus }: {
  selected: ObjectRef; frame: SceneFrame; t: Messages; close: () => void; focus: () => void;
}) {
  const cell = selected.kind === "cell" ? frame.raw.cells.find(item => item.id === selected.id) : undefined;
  const ue = selected.kind === "ue" ? frame.raw.ues.find(item => item.id === selected.id) : undefined;
  const pos = cell?.pos ?? ue?.pos;
  if (!pos) return null;
  const yesNo = (flag: boolean) => flag ? t.yes : t.no;
  const values = cell ? [
    [t.mode, t[cell.mode]], [t.tx, `${cell.tx_dbm.toFixed(1)} ${t.unitTx}`],
    [t.utilization, `${(cell.u_ratio * 100).toFixed(1)}%`], [t.ue, cell.n_ue],
  ] : ue ? [
    [t.serving, ue.serving < 0 ? t.disconnected : cellName(ue.serving, t)],
    [t.rlf, yesNo(ue.rlf)], [t.dropped, yesNo(ue.dropped)], [t.flash, yesNo(ue.ho_flash)],
  ] : [];
  return <aside className="object-detail" aria-label={t.details}>
    <div className="detail-title">
      <strong>{cell ? cellName(cell.id, t) : `${t.ue} ${selected.id}`}</strong>
      <button className="close-button" type="button" onClick={close} aria-label={t.close}>×</button>
    </div>
    <dl>
      <div><dt>{t.coordinates}</dt><dd>{pos.map(value => value.toFixed(1)).join(", ")} {t.unitMeters}</dd></div>
      {values.map(([key, value]) => <div key={key}><dt>{key}</dt><dd>{value}</dd></div>)}
    </dl>
    <button className="plain detail-focus" type="button" onClick={focus}>{t.focus}</button>
  </aside>;
}

export function Viewport({ title, subtitle, frame, options, revision, t }: ViewportProps) {
  const host = useRef<HTMLDivElement>(null);
  const scene = useRef<ReturnType<typeof createScene> | null>(null);
  const [selected, setSelected] = useState<ObjectRef | null>(null);
  const [focusValue, setFocusValue] = useState("");
  const [fps, setFps] = useState<number | null>(null);
  const [webglError, setWebglError] = useState(false);

  useEffect(() => {
    if (!host.current) return;
    try {
      const mounted = createScene(host.current, ROOM, { select: setSelected, fps: setFps });
      scene.current = mounted;
      return () => {
        mounted.dispose();
        scene.current = null;
      };
    } catch (error) {
      console.error(error);
      setWebglError(true);
    }
  }, []);
  useEffect(() => scene.current?.configure(options, cell => [
    `${cellName(cell.id, t)} · ${t[cell.mode].toUpperCase()}`, `${cell.n_ue} ${t.ue}`,
  ]), [options, t]);
  useEffect(() => scene.current?.apply(frame, revision), [frame, revision]);
  useEffect(() => scene.current?.select(selected), [selected]);

  const move = useCallback((value: string) => {
    setFocusValue(value);
    if (!value) {
      setSelected(null);
      scene.current?.focus(null);
      return;
    }
    const [kind, id] = value.split(":");
    const object: ObjectRef = { kind: kind === "cell" ? "cell" : "ue", id: +id };
    setSelected(object);
    scene.current?.focus(object);
  }, []);

  return <section className="viewport" aria-label={title}>
    <div className="canvas-wrap">
      <div className="canvas-host" ref={host} role="img" aria-label={`${t.viewer} · ${title}`} />
      <div className="view-caption">
        <CameraMenu cells={frame.cells.map(cell => cell.id).join(",")} ues={frame.ues.map(ue => ue.id).join(",")}
          value={focusValue} move={move} t={t} />
      </div>
      <div className="view-clock">
        <span aria-label={t.snapshot}>{frame.t.toFixed(1)} {t.unitSeconds}</span>
        {fps !== null && <span className="fps" aria-label={t.fps}>{fps} {t.fps}</span>}
      </div>
      {webglError && <p className="canvas-error" role="alert">{t.noWebgl}</p>}
      {selected && <Detail selected={selected} frame={frame} t={t} close={() => setSelected(null)}
        focus={() => move(`${selected.kind}:${selected.id}`)} />}
      <div className="view-help">{t.cameraHint}</div>
      <div className="view-name"><strong>{title}</strong><span>{subtitle}</span></div>
    </div>
    <dl className="hud">
      <div className="cell-modes"><dt>{t.cell}</dt><dd>
        <span className="on" title={t.on}><i />{frame.totals.on}</span>
        <span className="waking" title={t.waking}><i />{frame.totals.waking}</span>
        <span className="sleep" title={t.sleep}><i />{frame.totals.sleep}</span>
      </dd></div>
      <div><dt>{t.power}</dt><dd>{frame.power.toFixed(0)} <small>{t.unitPower}</small></dd></div>
      <div><dt>{t.energy}</dt><dd>{frame.energy.toFixed(1)} <small>{t.unitEnergy}</small></dd></div>
      <div><dt>{t.ho}</dt><dd>{frame.ho}</dd></div>
      <div><dt>{t.drop}</dt><dd className="drop-value">{frame.drops}</dd></div>
    </dl>
  </section>;
}
