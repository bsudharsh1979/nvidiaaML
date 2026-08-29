export type EvidenceType =
  | "COURSE_SOURCE"
  | "EXPECTED_RESULT"
  | "SIMULATED_RESULT"
  | "ACTUAL_RUN"
  | "TUTOR_INTERPRETATION"
  | "EXTERNAL_RESEARCH";

export interface Provenance {
  source_type: string;
  file: string;
  cell_index?: number;
  page?: number;
  section?: string;
  score?: number;
}

export interface TwinControl {
  key: string;
  label: string;
  type: "number" | "choice" | "boolean";
  min?: number;
  max?: number;
  step?: number;
  default?: number | boolean | string;
  unit?: string;
  help?: string;
  options?: { value: string; label: string }[];
}

export interface TwinMetric {
  key: string;
  label: string;
  unit?: string;
  help?: string;
}

export interface Twin {
  slug: string;
  title: string;
  subtitle: string;
  family: string;
  description: string;
  controls: TwinControl[];
  metrics: TwinMetric[];
  presets: { name: string; description: string; inputs: Record<string, unknown> }[];
  teaching_notes: string;
  predict_prompt?: string;
  concept_slugs: string[];
}

export interface Concept {
  slug: string;
  name: string;
  family: string;
  short_definition: string;
  twin_slug?: string | null;
  has_source?: boolean;
}

export interface Question {
  id: number;
  external_id: string;
  module: string;
  qtype: string;
  bloom: number;
  difficulty: number;
  prompt: string;
  options: string[];
  concept_slugs: string[];
  source_refs: Provenance[];
  evidence_type: EvidenceType;
}
