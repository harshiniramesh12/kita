"use client";

import { useCallback, useEffect, useRef, useState } from "react";

export type AudioFilter = "none" | "low-cut" | "voice-clarity";
export type RecordingError =
  | "unsupported"
  | "permission-denied"
  | "device-not-found"
  | "device-busy"
  | "filter-unavailable"
  | "unknown";

interface RecordingState {
  isRecording: boolean;
  duration: number;
  audioBlob: Blob | null;
  audioUrl: string | null;
  error: RecordingError | null;
  waveform: number[];
  averageLevel: number;
  peakLevel: number;
}

const WAVEFORM_BARS = 36;

export function useAudioRecorder() {
  const [state, setState] = useState<RecordingState>({
    isRecording: false,
    duration: 0,
    audioBlob: null,
    audioUrl: null,
    error: null,
    waveform: Array(WAVEFORM_BARS).fill(4),
    averageLevel: 0,
    peakLevel: 0,
  });

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const streamRef = useRef<MediaStream | null>(null);
  const audioContextRef = useRef<AudioContext | null>(null);
  const animationFrameRef = useRef<number | null>(null);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const levelSamplesRef = useRef<number[]>([]);
  const barsRef = useRef<number[]>(Array(WAVEFORM_BARS).fill(4));
  const frameCountRef = useRef(0);

  const releaseAudioResources = useCallback(() => {
    if (animationFrameRef.current !== null) {
      window.cancelAnimationFrame(animationFrameRef.current);
      animationFrameRef.current = null;
    }
    if (timerRef.current !== null) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    const audioContext = audioContextRef.current;
    audioContextRef.current = null;
    if (audioContext && audioContext.state !== "closed") {
      void audioContext.close();
    }
  }, []);

  useEffect(() => () => {
    const recorder = mediaRecorderRef.current;
    if (recorder?.state === "recording") {
      recorder.onstop = null;
      recorder.stop();
    }
    releaseAudioResources();
  }, [releaseAudioResources]);

  const startRecording = useCallback(async (filter: AudioFilter = "none") => {
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      setState((previous) => ({ ...previous, error: "unsupported" }));
      return;
    }

    try {
      const microphoneStream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = microphoneStream;

      let recordingStream = microphoneStream;
      let analyser: AnalyserNode | null = null;
      const AudioContextConstructor = window.AudioContext;

      if (AudioContextConstructor) {
        const audioContext = new AudioContextConstructor();
        audioContextRef.current = audioContext;
        const source = audioContext.createMediaStreamSource(microphoneStream);
        analyser = audioContext.createAnalyser();
        analyser.fftSize = 256;
        source.connect(analyser);

        if (filter !== "none") {
          const filterNode = audioContext.createBiquadFilter();
          filterNode.type = "highpass";
          filterNode.frequency.value = 100;
          filterNode.Q.value = 0.707;
          source.disconnect();
          source.connect(filterNode);

          if (filter === "voice-clarity") {
            const clarityNode = audioContext.createBiquadFilter();
            clarityNode.type = "peaking";
            clarityNode.frequency.value = 2500;
            clarityNode.gain.value = 3;
            clarityNode.Q.value = 1;
            filterNode.connect(analyser);
            filterNode.connect(clarityNode);
            const destination = audioContext.createMediaStreamDestination();
            clarityNode.connect(destination);
            recordingStream = destination.stream;
          } else {
            filterNode.connect(analyser);
            const destination = audioContext.createMediaStreamDestination();
            filterNode.connect(destination);
            recordingStream = destination.stream;
          }
        }

        await audioContext.resume();
      } else if (filter !== "none") {
        setState((previous) => ({ ...previous, error: "filter-unavailable" }));
        releaseAudioResources();
        return;
      }

      const mimeType = [
        "audio/webm;codecs=opus",
        "audio/webm",
        "audio/mp4",
        "audio/ogg;codecs=opus",
      ].find((candidate) => MediaRecorder.isTypeSupported(candidate));
      const mediaRecorder = mimeType
        ? new MediaRecorder(recordingStream, { mimeType })
        : new MediaRecorder(recordingStream);
      mediaRecorderRef.current = mediaRecorder;
      audioChunksRef.current = [];
      levelSamplesRef.current = [];
      barsRef.current = Array(WAVEFORM_BARS).fill(4);
      frameCountRef.current = 0;

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };

      mediaRecorder.onstop = () => {
        if (audioChunksRef.current.length === 0) {
          setState((previous) => ({ ...previous, isRecording: false, error: "unknown" }));
          releaseAudioResources();
          return;
        }
        const type = mediaRecorder.mimeType || audioChunksRef.current[0]?.type || "application/octet-stream";
        const audioBlob = new Blob(audioChunksRef.current, { type });
        const audioUrl = URL.createObjectURL(audioBlob);
        const levels = levelSamplesRef.current;
        const averageLevel = levels.length
          ? Math.round(levels.reduce((total, level) => total + level, 0) / levels.length)
          : 0;

        setState((previous) => ({
          ...previous,
          isRecording: false,
          audioBlob,
          audioUrl,
          averageLevel,
          peakLevel: levels.reduce((peak, level) => Math.max(peak, level), 0),
          waveform: barsRef.current,
        }));
        releaseAudioResources();
      };

      mediaRecorder.onerror = () => {
        setState((previous) => ({ ...previous, isRecording: false, error: "unknown" }));
        releaseAudioResources();
      };

      mediaRecorder.start();
      setState((previous) => ({
        ...previous,
        isRecording: true,
        duration: 0,
        error: null,
        waveform: Array(WAVEFORM_BARS).fill(4),
        averageLevel: 0,
        peakLevel: 0,
      }));

      timerRef.current = setInterval(() => {
        setState((previous) => ({ ...previous, duration: previous.duration + 1 }));
      }, 1000);

      if (analyser) {
        const frequencyData = new Uint8Array(analyser.frequencyBinCount);
        const timeData = new Uint8Array(analyser.fftSize);
        const draw = () => {
          analyser?.getByteFrequencyData(frequencyData);
          analyser?.getByteTimeDomainData(timeData);
          const bars = Array.from({ length: WAVEFORM_BARS }, (_, index) => {
            const start = Math.floor((index * frequencyData.length) / WAVEFORM_BARS);
            const end = Math.max(start + 1, Math.floor(((index + 1) * frequencyData.length) / WAVEFORM_BARS));
            const average = frequencyData.slice(start, end).reduce((total, value) => total + value, 0) / (end - start);
            return Math.max(4, Math.round((average / 255) * 100));
          });
          let squareTotal = 0;
          for (const value of timeData) {
            const sample = (value - 128) / 128;
            squareTotal += sample * sample;
          }
          const level = Math.min(100, Math.round(Math.sqrt(squareTotal / timeData.length) * 100));
          levelSamplesRef.current.push(level);
          barsRef.current = bars;
          frameCountRef.current += 1;
          if (frameCountRef.current % 3 === 0) {
            setState((previous) => ({ ...previous, waveform: bars }));
          }
          animationFrameRef.current = window.requestAnimationFrame(draw);
        };
        animationFrameRef.current = window.requestAnimationFrame(draw);
      }
    } catch (error) {
      releaseAudioResources();
      const errorName = error instanceof DOMException ? error.name : "";
      const recordingError: RecordingError =
        errorName === "NotAllowedError" || errorName === "SecurityError"
          ? "permission-denied"
          : errorName === "NotFoundError" || errorName === "DevicesNotFoundError"
            ? "device-not-found"
            : errorName === "NotReadableError" || errorName === "TrackStartError"
              ? "device-busy"
              : errorName === "NotSupportedError"
                ? "unsupported"
                : "unknown";
      setState((previous) => ({ ...previous, isRecording: false, error: recordingError }));
    }
  }, [releaseAudioResources]);

  const stopRecording = useCallback(() => {
    const recorder = mediaRecorderRef.current;
    if (recorder?.state === "recording") {
      recorder.stop();
    }
    if (timerRef.current !== null) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }, []);

  const resetRecording = useCallback(() => {
    if (state.audioUrl) {
      URL.revokeObjectURL(state.audioUrl);
    }
    if (mediaRecorderRef.current?.state === "recording") {
      mediaRecorderRef.current.stop();
    }
    releaseAudioResources();
    mediaRecorderRef.current = null;
    audioChunksRef.current = [];
    levelSamplesRef.current = [];
    barsRef.current = Array(WAVEFORM_BARS).fill(4);
    setState({
      isRecording: false,
      duration: 0,
      audioBlob: null,
      audioUrl: null,
      error: null,
      waveform: Array(WAVEFORM_BARS).fill(4),
      averageLevel: 0,
      peakLevel: 0,
    });
  }, [releaseAudioResources, state.audioUrl]);

  const formatDuration = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins.toString().padStart(2, "0")}:${secs.toString().padStart(2, "0")}`;
  };

  return {
    ...state,
    startRecording,
    stopRecording,
    resetRecording,
    formatDuration,
  };
}
