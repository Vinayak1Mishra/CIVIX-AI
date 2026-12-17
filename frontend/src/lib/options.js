// One place for the lists used by forms, filters and charts
export const CATEGORIES = [
  { id: 'plastic', label: 'Plastic', hint: 'Bags, bottles, packaging', color: '#059669' },
  { id: 'organic', label: 'Organic', hint: 'Food and garden waste', color: '#2563eb' },
  { id: 'paper', label: 'Paper', hint: 'Cardboard and paper', color: '#d97706' },
  { id: 'metal', label: 'Metal', hint: 'Cans and scrap', color: '#db2777' },
  { id: 'construction', label: 'Construction', hint: 'Debris and rubble', color: '#0891b2' },
  { id: 'mixed', label: 'Mixed', hint: 'Unsegregated garbage', color: '#7c3aed' },
];
export const categoryColor = (id) => CATEGORIES.find((c) => c.id === id)?.color ?? '#64748b';

export const STATUSES = [
  { id: 'registered', label: 'Registered' },
  { id: 'pending_review', label: 'Approved, needs a worker' },
  { id: 'assigned', label: 'Worker assigned' },
  { id: 'in_progress', label: 'Cleaning in progress' },
  { id: 'verification_pending', label: 'Verification pending' },
  { id: 'resolved', label: 'Resolved' },
  { id: 'reopened', label: 'Reopened' },
  { id: 'rejected', label: 'Rejected' },
];
export const SEVERITIES = ['critical', 'high', 'medium', 'low'];

// Pin colours: red = waiting, orange = being cleaned or checked, green = done, gray = rejected
export const pinColor = (status) => {
  if (status === 'resolved') return 'green';
  if (status === 'in_progress' || status === 'verification_pending') return 'orange';
  return status === 'rejected' ? 'gray' : 'red';
};
