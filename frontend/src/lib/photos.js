/** Newest photo of a kind: a place cleaned twice has two after-cleaning photos. */
export const latestPhoto = (complaint, kind) =>
  (complaint?.images || []).filter((i) => i.image_type === kind).sort((a, b) => (a.created_at < b.created_at ? 1 : -1))[0];

export const hasRealAi = (complaint) => complaint?.ai_analysis?.model_mode === 'real';
