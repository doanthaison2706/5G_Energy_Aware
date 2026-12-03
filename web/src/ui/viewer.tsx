"use client";

import { useCallback, useEffect, useRef, useState, type ChangeEvent } from "react";
import { ReplaySource, type FrameSource } from "../frame-source.ts";
import { ROOM, SEED, UE_COUNTS } from "../indoor.ts";
import { MockSource } from "../mock-source.ts";
import { projectFrame } from "../project-frame.ts";
import type { Quality, SceneOptions, Theme } from "../scene/options.ts";
import { messages, type Language } from "./i18n.ts";
import { Viewport } from "./viewport.tsx";

type Preset = keyof typeof UE_COUNTS;
interface Session { left: FrameSource; right?: FrameSource; file?: string }

function mockSession(preset: Preset): Session {
  return { left: new MockSource(SEED, "all_on", preset), right: new MockSource(SEED, "agent", preset) };
}

function sample(session: Session, t: number) {
  return { t, left: projectFrame(session.left.seek(t)),
    right: session.right ? projectFrame(session.right.seek(t)) : undefined };
}

function elapsed(t: number) {
  const tenths = Math.round(t * 10);
  return `${Math.floor(tenths / 600)}:${((tenths % 600) / 10).toFixed(1).padStart(4, "0")}`;
}

export default function Viewer() {
  const [language, setLanguage] = useState<Language>("vi");
  const t = messages[language];
  useEffect(() => {
    document.documentElement.lang = language;
    document.title = `${t.product} · ${t.viewer}`;
  }, [language, t]);

  const [preset, setPreset] = useState<Preset>("train");
  const [session, setSession] = useState(() => mockSession("train"));
  const [playhead, setPlayhead] = useState(() => sample(session, 0));
  const [split, setSplit] = useState(true);
  const [running, setRunning] = useState(true);
  const [speed, setSpeed] = useState(1);
  const [revision, setRevision] = useState(0);
  const [options, setOptions] = useState<SceneOptions>({
    theme: "light", quality: "medium", links: true, coverage: true, shell: false, labels: true, bloom: true,
  });
  const [fileError, setFileError] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);
  const importSequence = useRef(0);
  const cursor = useRef(0);
  const { startTime, endTime } = session.left;

  const seek = useCallback((value: number) => {
    const time = Math.max(startTime, Math.min(endTime, value));
    cursor.current = time;
    setPlayhead(sample(session, time));
  }, [session, startTime, endTime]);

  function scrub(value: number) {
    setRevision(rev => rev + 1);
    seek(value);
  }

  useEffect(() => {
    if (!running) return;
    let previous = performance.now();
    let handle: number;
    function advance(now: number) {
      if (now - previous >= 30) {
        seek(cursor.current + Math.min((now - previous) / 1000, 0.15) * speed);
        previous = now;
      }
      if (cursor.current >= endTime) setRunning(false);
      else handle = requestAnimationFrame(advance);
    }
    handle = requestAnimationFrame(advance);
    return () => cancelAnimationFrame(handle);
  }, [running, speed, endTime, seek]);

  function switchSession(next: Session, run: boolean) {
    cursor.current = next.left.startTime;
    setRevision(rev => rev + 1);
    setSession(next);
    setPlayhead(sample(next, cursor.current));
    setRunning(run);
  }

  function useMock(selected: Preset) {
    importSequence.current += 1;
    setFileError(false);
    setPreset(selected);
    switchSession(mockSession(selected), true);
  }

  async function openReplay(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    const sequence = ++importSequence.current;
    try {
      const left = new ReplaySource(await file.text());
      if (sequence !== importSequence.current) return;
      setFileError(false);
      setSplit(false);
      switchSession({ left, file: file.name }, false);
    } catch {
      if (sequence === importSequence.current) setFileError(true);
    }
  }

  function togglePlayback() {
    if (!running && cursor.current >= endTime) scrub(startTime);
    setRunning(!running);
  }

  const comparing = split && !!playhead.right;
  const saved = comparing && playhead.left.energy > 0 && playhead.right
    ? 100 * (1 - playhead.right.energy / playhead.left.energy)
    : null;
  const labels = ["links", "coverage", "labels", "shell", "bloom"] as const;

  return <div className="app-shell" data-theme={options.theme}>
    <header className="topbar">
      <div className="topbar-inner">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true"><i /><i /><i /></span>
          <div><strong>{t.product}</strong><span>{t.scenario}</span></div>
        </div>
        <div className="header-actions">
          <select className="plain" aria-label={t.language} value={language}
            onChange={e => setLanguage(e.target.value as Language)}>
            <option value="vi">{t.vi}</option><option value="en">{t.en}</option>
          </select>
          <select className="plain" aria-label={t.brightness} value={options.theme}
            onChange={e => setOptions({ ...options, theme: e.target.value as Theme })}>
            <option value="light">{t.light}</option><option value="dark">{t.dark}</option>
          </select>
          <div className="segmented" role="group" aria-label={t.layout}>
            <button type="button" aria-pressed={!comparing} onClick={() => setSplit(false)}>{t.single}</button>
            <button type="button" aria-pressed={comparing} onClick={() => {
              if (session.file) useMock(preset);
              setSplit(true);
            }}>{t.split}</button>
          </div>
          <select className="speed plain" aria-label={t.speed} value={speed} onChange={e => setSpeed(+e.target.value)}>
            {[0.5, 1, 2, 5, 10].map(s => <option key={s} value={s}>{s}×</option>)}
          </select>
          <button className="play" type="button" disabled={startTime === endTime}
            onClick={togglePlayback} aria-label={running ? t.pause : t.play}
            title={running ? t.pause : t.play}>
            <span aria-hidden="true">{running ? "Ⅱ" : "▶"}</span>
          </button>
        </div>
      </div>
    </header>
    <main>
      <div className="workspace-header">
        <div className="workspace-copy">
          <div className="workspace-path">{t.viewer} <b>/</b> {t.phase}</div>
          <h1>{t.scenario}</h1>
          <div className="workspace-detail">
            <span>{ROOM.join(" × ")} {t.unitMeters}</span><i />
            <span>{playhead.left.ues.length} {t.ue}</span><i />
            <span>{session.file ?? `${t.seed} ${SEED} · ${endTime} ${t.unitSeconds}`}</span>
          </div>
        </div>
        <div className="workspace-actions">
          {comparing && <div className="saving"><span>{t.saving}</span>
            <strong>{saved === null ? "—" : `${saved.toFixed(1)}%`}</strong></div>}
          <span className={session.file ? "badge replay-badge" : "badge mock-badge"}>
            <i />{session.file ? t.replay : t.mock}
          </span>
          {session.file
            ? <button className="plain" type="button" onClick={() => useMock(preset)}>{t.backToMock}</button>
            : <select className="plain" aria-label={t.scenarioPreset} value={preset}
              onChange={event => useMock(event.target.value as Preset)}>
              <option value="train">{t.train}</option><option value="test1">{t.test1}</option>
            </select>}
          <input type="file" accept=".json,application/json" ref={fileInput} onChange={openReplay}
            hidden aria-label={t.replayFile} />
          <button type="button" className="plain" onClick={() => fileInput.current?.click()}>
            <span aria-hidden="true">↥</span> {t.openReplay}
          </button>
        </div>
      </div>
      {fileError && <p className="file-error" role="alert">{t.invalidReplay}</p>}

      <div className={comparing ? "panels split" : "panels"}>
        <Viewport key={session.file ?? "mock"} title={session.file ? t.replay : "all_on"}
          subtitle={session.file ? t.fromFile : t.baseline}
          frame={playhead.left} options={options} revision={revision} t={t} />
        {comparing && playhead.right && <Viewport title="agent" subtitle={t.agent}
          frame={playhead.right} options={options} revision={revision} t={t} />}
      </div>

      <div className="legend" aria-label={t.legend}>
        <span className="legend-prefix">{t.cell}</span>
        <span className="on"><i />{t.on}</span><span className="waking"><i />{t.waking}</span>
        <span className="sleep"><i />{t.sleep}</span>
        <span className="legend-prefix ue-prefix">{t.ue}</span>
        <span className="connected"><i />{t.connected}</span>
        <span className="disconnected"><i />{t.disconnected}</span>
        <span className="handover"><i />{t.ho}</span><span className="rlf"><i />{t.rlf}</span>
        <span className="drop"><i />{t.drop}</span>
      </div>

      <div className="transport" aria-label={t.playback}>
        <button className="icon-button" type="button" aria-label={t.rewind} title={t.rewind}
          onClick={() => scrub(startTime)}>↶</button>
        <div className="timeline">
          <span className="time-readout"><b>{elapsed(playhead.t)}</b><span> / {elapsed(endTime)}</span></span>
          <input aria-label={t.cursor} type="range" min={startTime} max={endTime}
            step="any" value={playhead.t} disabled={startTime === endTime} onChange={event => scrub(+event.target.value)} />
        </div>
        <div className="view-controls" role="group" aria-label={t.layers}>
          {labels.map(key => <button key={key} type="button" className="toggle" aria-pressed={options[key]}
            title={key === "bloom" && options.quality !== "high" ? t.bloomHigh : undefined}
            disabled={key === "bloom" && options.quality !== "high"}
            onClick={() => setOptions({ ...options, [key]: !options[key] })}>
            <span className="switch" aria-hidden="true" />{t[key]}
          </button>)}
        </div>
        <select className="plain" aria-label={t.quality} value={options.quality}
          onChange={event => setOptions({ ...options, quality: event.target.value as Quality })}>
          {(["low", "medium", "high"] as const).map(q => <option value={q} key={q}>{t[q]}</option>)}
        </select>
      </div>
    </main>
  </div>;
}
