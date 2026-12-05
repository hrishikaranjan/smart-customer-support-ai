/**
 * The API sends UTC timestamps ending in "Z". Older rows may lack the "Z";
 * treat those as UTC too so times are never shifted by the viewer's timezone.
 */
export function parseServerDate(value) {
  if (!value) return new Date();
  const hasZone = /[zZ]$|[+-]\d\d:?\d\d$/.test(value);
  return new Date(hasZone ? value : `${value}Z`);
}

export function formatDateTime(value) {
  return parseServerDate(value).toLocaleString([], {
    month: "short", day: "numeric", year: "numeric", hour: "2-digit", minute: "2-digit",
  });
}

export function formatShortDateTime(value) {
  return parseServerDate(value).toLocaleString([], {
    month: "short", day: "numeric", hour: "2-digit", minute: "2-digit",
  });
}

export function formatTime(value) {
  return parseServerDate(value).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}
