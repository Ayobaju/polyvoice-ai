"use client";

import { useEffect, useRef, useState } from "react";
import { Mic, Pause, Play, Square, Upload } from "lucide-react";
import clsx from "clsx";

interface RecorderProps {
  onRecordingComplete: (file: File) => void;
  onFileSelected: (file: File) => void;
  disabled?: boolean;
}

type RecordingState = "idle" | "recording" | "paused";

export function Recorder({ onRecordingComplete, onFileSelected, disabled }: RecorderProps) {
  const [state, setState] = useState<RecordingState>("idle");
  const [elapsed, setElapsed] = useState(0);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const streamRef = useRef<MediaStream | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const rafRef = useRef<number | null>(null);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => () => cleanup(), []);

  function cleanup() {
    if (rafRef.current) cancelAnimationFrame(rafRef.current);
    if (timerRef.current) clearInterval(timerRef.current);
    streamRef.current?.getTracks().forEach((t) => t.stop());
  }

  function drawWaveform() {
    const canvas = canvasRef.current;
    const analyser = analyserRef.current;
    if (!canvas || !analyser) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const bufferLength = analyser.frequencyBinCount;
    const dataArray = new Uint8Array(bufferLength);

    const render = () => {
      analyser.getByteTimeDomainData(dataArray);
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.lineWidth = 2;
      ctx.strokeStyle = "#3d5df5";
      ctx.beginPath();
      const sliceWidth = canvas.width / bufferLength;
      let x = 0;
      for (let i = 0; i < bufferLength; i++) {
        const v = dataArray[i] / 128.0;
        const y = (v * canvas.height) / 2;
        i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
        x += sliceWidth;
      }
      ctx.lineTo(canvas.width, canvas.height / 2);
      ctx.stroke();
      rafRef.current = requestAnimationFrame(render);
    };
    render();
  }

  async function startRecording() {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    streamRef.current = stream;

    const audioCtx = new AudioContext();
    const source = audioCtx.createMediaStreamSource(stream);
    const analyser = audioCtx.createAnalyser();
    analyser.fftSize = 2048;
    source.connect(analyser);
    analyserRef.current = analyser;
    drawWaveform();

    const recorder = new MediaRecorder(stream);
    chunksRef.current = [];
    recorder.ondataavailable = (e) => chunksRef.current.push(e.data);
    recorder.onstop = () => {
      const blob = new Blob(chunksRef.current, { type: "audio/webm" });
      const file = new File([blob], `recording-${Date.now()}.webm`, { type: "audio/webm" });
      onRecordingComplete(file);
      cleanup();
    };
    recorder.start();
    mediaRecorderRef.current = recorder;

    setElapsed(0);
    timerRef.current = setInterval(() => setElapsed((e) => e + 1), 1000);
    setState("recording");
  }

  function pauseOrResume() {
    const recorder = mediaRecorderRef.current;
    if (!recorder) return;
    if (state === "recording") {
      recorder.pause();
      setState("paused");
      if (timerRef.current) clearInterval(timerRef.current);
    } else if (state === "paused") {
      recorder.resume();
      setState("recording");
      timerRef.current = setInterval(() => setElapsed((e) => e + 1), 1000);
    }
  }

  function stopRecording() {
    mediaRecorderRef.current?.stop();
    setState("idle");
    if (timerRef.current) clearInterval(timerRef.current);
  }

  function formatTime(s: number) {
    const m = Math.floor(s / 60).toString().padStart(2, "0");
    const sec = (s % 60).toString().padStart(2, "0");
    return `${m}:${sec}`;
  }

  return (
    <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-sm">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <span
            className={clsx(
              "h-2.5 w-2.5 rounded-full",
              state === "recording" ? "bg-red-500 animate-pulse" : "bg-slate-300 dark:bg-slate-700"
            )}
          />
          <span className="text-sm font-medium text-slate-600 dark:text-slate-300">
            {state === "recording" ? "Recording" : state === "paused" ? "Paused" : "Ready"}
          </span>
        </div>
        <span className="tabular-nums text-sm text-slate-500 dark:text-slate-400">{formatTime(elapsed)}</span>
      </div>

      <canvas ref={canvasRef} width={600} height={80} className="w-full h-20 rounded-lg bg-slate-50 dark:bg-slate-950 mb-5" />

      <div className="flex items-center gap-3">
        <div className="relative">
          {state === "recording" && (
            <span className="absolute inset-0 rounded-full bg-red-500/40 animate-pulseRing" />
          )}
          <button
            disabled={disabled}
            onClick={state === "idle" ? startRecording : stopRecording}
            className={clsx(
              "focus-ring relative flex h-14 w-14 items-center justify-center rounded-full text-white transition-transform active:scale-95 disabled:opacity-50",
              state === "idle" ? "bg-brand-500 hover:bg-brand-600" : "bg-red-500 hover:bg-red-600"
            )}
            aria-label={state === "idle" ? "Start recording" : "Stop recording"}
          >
            {state === "idle" ? <Mic size={24} /> : <Square size={20} />}
          </button>
        </div>

        {state !== "idle" && (
          <button
            onClick={pauseOrResume}
            className="focus-ring flex h-11 w-11 items-center justify-center rounded-full border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800"
            aria-label={state === "recording" ? "Pause recording" : "Resume recording"}
          >
            {state === "recording" ? <Pause size={18} /> : <Play size={18} />}
          </button>
        )}

        <label className="focus-ring ml-auto flex cursor-pointer items-center gap-2 rounded-full border border-slate-200 dark:border-slate-700 px-4 py-2.5 text-sm font-medium text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800">
          <Upload size={16} />
          Upload audio
          <input
            type="file"
            accept=".mp3,.wav,.m4a,.aac,.flac,audio/*"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) onFileSelected(f);
              e.target.value = "";
            }}
          />
        </label>
      </div>
    </div>
  );
}
