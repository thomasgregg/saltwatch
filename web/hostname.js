const saltwatchHostnameId = "text/Local Web Address";
const saltwatchHostnameStatusId = "text_sensor/Web Address Status";
const saltwatchHostnameDraft = new WeakMap();

function saltwatchInputHostname(value) {
  const trimmed = value.trim();
  const suffix = ".local";
  return trimmed.length > suffix.length && trimmed.toLowerCase().endsWith(suffix)
    ? trimmed.slice(0, -suffix.length)
    : value;
}

function saltwatchPreviewHostname(table, entity, input) {
  const label = saltwatchInputHostname(input.value);
  if (label !== input.value) {
    input.value = label;
  }
  const hostname = label.trim().toLowerCase();
  if (hostname === entity.value) {
    saltwatchHostnameDraft.delete(table);
  } else {
    saltwatchHostnameDraft.set(table, hostname);
  }
  table.requestUpdate();
}

function saltwatchEndHostnameEdit(table) {
  if (saltwatchHostnameDraft.delete(table)) {
    table.requestUpdate();
  }
}

function saltwatchHostnameStatus(table, entity) {
  if (entity.unique_id !== saltwatchHostnameStatusId || !saltwatchHostnameDraft.has(table)) {
    return entity.state;
  }
  const hostname = saltwatchHostnameDraft.get(table);
  if (!hostname) {
    return "Preview: Generated address";
  }
  if (!/^[a-z0-9](?:[a-z0-9-]{0,29}[a-z0-9])?$/.test(hostname)) {
    return "Use up to 31 letters, digits or hyphens.";
  }
  return `Preview: ${hostname}.local`;
}
