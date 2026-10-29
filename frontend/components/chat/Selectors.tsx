"use client";

import { Select } from "@/components/ui/Field";
import type { ModelChoice, Options, Preferences } from "@/types";

const ENGINE_GROUPS: { engine: ModelChoice["engine"]; label: string }[] = [
  { engine: "gemini", label: "Gemini (listens to audio)" },
  { engine: "openai_audio", label: "OpenAI audio (listens to audio)" },
  { engine: "whisper", label: "Whisper + text LLM (transcript only)" },
];

interface SelectorsProps {
  options: Options | null;
  preferences: Preferences;
  onChange: (patch: Partial<Preferences>) => void;
  disabled?: boolean;
}

export function Selectors({ options, preferences, onChange, disabled }: SelectorsProps) {
  const isDisabled = disabled || !options;

  return (
    <div className="flex flex-col gap-2 sm:flex-row">
      <Select
        label="Language"
        value={preferences.language}
        onChange={(language) => onChange({ language })}
        disabled={isDisabled}
      >
        {options?.languages.map((language) => (
          <option key={language.value} value={language.value}>
            {language.label}
          </option>
        ))}
      </Select>

      <Select
        label="Model"
        value={preferences.model}
        onChange={(model) => onChange({ model })}
        disabled={isDisabled || !options?.models.length}
      >
        {options && !options.models.length && <option value="">No models: add an API key in Settings</option>}
        {ENGINE_GROUPS.map((group) => {
          const models = options?.models.filter((model) => model.engine === group.engine) ?? [];
          if (!models.length) return null;
          return (
            <optgroup key={group.engine} label={group.label}>
              {models.map((model) => (
                <option key={model.id} value={model.id}>
                  {model.label}
                </option>
              ))}
            </optgroup>
          );
        })}
      </Select>

      <Select
        label="Speaker"
        value={preferences.speakerNativeness}
        onChange={(speakerNativeness) => onChange({ speakerNativeness })}
        disabled={isDisabled}
      >
        {options?.speaker_types.map((speaker) => (
          <option key={speaker.value} value={speaker.value}>
            {speaker.label}
          </option>
        ))}
      </Select>
    </div>
  );
}
