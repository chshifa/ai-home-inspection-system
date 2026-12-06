export interface Issue {
  id: number; issue_name: string; category: string; description: string;
  approximate_location: string | null; visual_evidence: string | null;
  severity: string; severity_basis: string | null; confidence: string;
  recommended_action: string | null;
  reference_sections: RefSection[];
}
export interface RefSection {
  document?: string; chapter?: string | null; section?: string | null;
  page_number?: number | null; excerpt?: string; relevance?: string; score?: number;
}
export interface Analysis {
  id: number; image_id: number; status: string;
  area_identified: string | null; overall_description: string | null;
  image_quality: string | null; limitations: string[];
  positive_observations: string[]; additional_inspection_needed: string[];
  overall_assessment: string | null; error_message: string | null;
  model_used: string | null; analyzed_at: string | null; issues: Issue[];
}
export interface InspectionImage {
  id: number; inspection_id: number; original_filename: string; mime_type: string;
  file_format: string; file_size: number; width: number | null; height: number | null;
  area: string; notes: string | null; created_at: string | null;
  file_url: string; analysis: Analysis | null;
}
export interface Inspection {
  id: number; title: string; property_type: string; location: string | null;
  description: string | null; notes: string | null; status: string;
  created_at: string | null; updated_at: string | null; image_count: number;
  images: InspectionImage[];
}
export interface InspectionSummary {
  id: number; title: string; property_type: string; location: string | null;
  status: string; created_at: string | null; image_count: number;
  issue_count: number; analyzed_count: number; cover_image_id: number | null;
}
export interface DashboardStats {
  total_inspections: number; completed: number; partially_completed: number; failed: number;
  total_photographs: number; total_issues: number; high_severity_issues: number;
  references_ready: number; reference_chunks: number;
  activity: { date: string; count: number }[];
  recent: InspectionSummary[];
}
export interface ReferenceDoc {
  id: number; name: string; mime_type: string; file_size: number;
  status: string; chunk_count: number; error_message: string | null; created_at: string | null;
}
export interface ConfigStatus {
  gemini_configured: boolean; gemini_model: string; gemini_hint: string | null;
  reference_documents: number; references_ready: number; reference_chunks: number; max_upload_mb: number;
}
export const AREAS = ['Wall', 'Ceiling', 'Floor', 'Roof', 'Door / Window', 'Staircase', 'Bathroom', 'Kitchen', 'Exterior', 'General'];
