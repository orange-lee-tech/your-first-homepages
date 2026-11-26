const entities = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (character) => entities[character]);
}

function eventPosition(index, count, isRtl) {
  if (count <= 1) return 50;
  const visualIndex = isRtl ? count - 1 - index : index;
  return 16 + visualIndex * (68 / (count - 1));
}

function timelineEventMarkup(event, index, count, isRtl, copy) {
  const position = eventPosition(index, count, isRtl);
  const edgeClass = position < 30 ? " edge-start" : position > 70 ? " edge-end" : "";
  const labelClass = index % 2 === 0 ? " label-up" : " label-down";
  const nodeClass = event.type === "milestone" ? "is-milestone" : "is-progress";
  const title = escapeHtml(copy.text(event.title));
  const date = escapeHtml(event.date || event.year);
  const summary = escapeHtml(copy.text(event.summary));
  const href = escapeHtml(copy.href(event.target));
  const capabilities = escapeHtml((event.capabilityIds || []).join(" · "));

  return `
    <div class="timeline-event ${nodeClass}${labelClass}${edgeClass}"
      style="left:${position}%" data-year="${escapeHtml(event.year)}" data-capabilities="${capabilities}">
      <button type="button" class="event-node" aria-label="${title}, ${date}" aria-expanded="false"></button>
      <span class="event-label" aria-hidden="true">${title}</span>
      <div class="event-detail">
        <span class="event-date">${date}</span>
        <strong>${title}</strong>
        <span>${summary}</span>
        ${event.target ? `<a href="${href}">${escapeHtml(copy.detail)} →</a>` : ""}
      </div>
    </div>
  `;
}

export function renderTimelineMarkup(events, copy) {
  const grouped = new Map();
  for (const event of events) {
    if (!grouped.has(event.year)) grouped.set(event.year, []);
    grouped.get(event.year).push(event);
  }

  const years = [...grouped.keys()].sort((a, b) => a - b);
  return years.map((year, rowIndex) => {
    const rowEvents = grouped.get(year);
    const isRtl = rowIndex % 2 === 1;
    return `
      <div class="timeline-row ${isRtl ? "is-rtl" : "is-ltr"}" data-timeline-year="${escapeHtml(year)}">
        <strong class="timeline-year">${escapeHtml(year)}</strong>
        <span class="timeline-direction" aria-hidden="true">→</span>
        ${rowEvents.map((event, index) => timelineEventMarkup(event, index, rowEvents.length, isRtl, copy)).join("")}
      </div>
    `;
  }).join("");
}
