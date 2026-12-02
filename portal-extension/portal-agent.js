/* YojanaMitra supervised official-portal form filler.
 *
 * This content script deliberately does not submit forms, click login buttons,
 * solve CAPTCHA, read OTP, upload files, enter Aadhaar or perform e-signing.
 */

'use strict';

(() => {
  if (window.top !== window || document.getElementById('ym-portal-assistant-host')) return;

  const FIELD_ALIASES = {
    name: ['full name', 'applicant name', 'name of applicant', 'beneficiary name', 'candidate name', 'your name', 'पूरा नाम', 'आवेदक का नाम', 'पूरું નામ', 'અરજદારનું નામ'],
    email: ['email', 'email address', 'e mail', 'applicant email', 'ईमेल', 'ईमेल पता', 'ઈમેલ', 'ઈમેલ સરનામું'],
    mobile: ['mobile', 'mobile number', 'phone', 'phone number', 'contact number', 'applicant mobile', 'मोबाइल नंबर', 'संपर्क नंबर', 'મોબાઇલ નંબર', 'સંપર્ક નંબર'],
    gender: ['gender', 'sex', 'लिंग', 'લિંગ'],
    state_code: ['state', 'state ut', 'state/ut', 'domicile state', 'resident state', 'राज्य', 'निवास राज्य', 'રાજ્ય', 'રહેઠાણનું રાજ્ય'],
    date_of_birth: ['date of birth', 'birth date', 'dob', 'd o b', 'जन्म तिथि', 'जन्म दिनांक', 'જન્મ તારીખ'],
    occupation: ['occupation', 'profession', 'employment', 'work type', 'व्यवसाय', 'पेशा', 'વ્યવસાય', 'રોજગાર'],
    annual_income: ['annual income', 'family income', 'household income', 'yearly income', 'income per annum', 'वार्षिक आय', 'परिवार की आय', 'વાર્ષિક આવક', 'પરિવારની આવક'],
    social_category: ['social category', 'category', 'caste category', 'community category', 'reservation category', 'सामाजिक वर्ग', 'जाति वर्ग', 'સામાજિક વર્ગ', 'જાતિ વર્ગ'],
    land_holding: ['land holding', 'landholding', 'land area', 'agricultural land', 'farm area', 'land size', 'भूमि धारिता', 'जमीन का क्षेत्र', 'જમીન ધારણ', 'જમીનનું ક્ષેત્રફળ'],
    is_income_tax_payer: ['income tax payer', 'income taxpayer', 'tax payer', 'pay income tax', 'आयकरदाता', 'आयकर भरते हैं', 'આવકવેરા દાતા', 'આવકવેરો ભરો છો'],
  };

  const MANUAL_PATTERN = /\b(otp|one time password|captcha|aadhaar|aadhar|password|passcode|pin|e[- ]?sign|digital signature|upload|document|attachment)\b/i;
  const NEGATIVE_NAME_PATTERN = /\b(father|mother|spouse|guardian|nominee|bank|account holder)\b/i;
  const SKIP_TYPES = new Set(['hidden', 'submit', 'button', 'reset', 'image']);
  let active = true;
  let plan = null;
  let overlayHost = null;
  let shadow = null;
  let mutationObserver = null;
  let scanTimer = null;
  let lastResults = { filled: [], existing: [], unresolved: [], manual: [] };

  function normalize(value) {
    return String(value ?? '')
      .normalize('NFKC')
      .toLowerCase()
      .replace(/[_\-\/\\.:()[\]{}]+/g, ' ')
      .replace(/[^\p{L}\p{N}* ]/gu, ' ')
      .replace(/\s+/g, ' ')
      .trim();
  }

  function visible(element) {
    if (!(element instanceof HTMLElement)) return false;
    const style = getComputedStyle(element);
    const box = element.getBoundingClientRect();
    return style.display !== 'none' && style.visibility !== 'hidden' && box.width > 0 && box.height > 0;
  }

  function labelsFor(control) {
    const labels = [];
    if (control.id) {
      try {
        document.querySelectorAll(`label[for="${CSS.escape(control.id)}"]`).forEach((label) => labels.push(label.textContent || ''));
      } catch {
        // An invalid third-party ID should not stop the assistant.
      }
    }
    const wrapping = control.closest('label');
    if (wrapping) labels.push(wrapping.textContent || '');
    const group = control.closest('fieldset');
    const legend = group?.querySelector('legend');
    if (legend) labels.push(legend.textContent || '');
    const ariaLabelledBy = control.getAttribute('aria-labelledby');
    if (ariaLabelledBy) {
      ariaLabelledBy.split(/\s+/).forEach((id) => {
        const node = document.getElementById(id);
        if (node) labels.push(node.textContent || '');
      });
    }
    return labels;
  }

  function descriptor(control) {
    const values = [
      ...labelsFor(control),
      control.getAttribute('aria-label'),
      control.getAttribute('placeholder'),
      control.getAttribute('name'),
      control.getAttribute('id'),
      control.getAttribute('autocomplete'),
      control.getAttribute('title'),
    ].filter(Boolean);
    return normalize(values.join(' ')).slice(0, 500);
  }

  function allControls() {
    return [...document.querySelectorAll('input, select, textarea')].filter((control) => {
      if (!visible(control) || control.disabled) return false;
      if (control instanceof HTMLInputElement && SKIP_TYPES.has(control.type.toLowerCase())) return false;
      return true;
    });
  }

  function aliasesFor(field) {
    const aliases = [field.label, field.field_key.replaceAll('_', ' '), ...(FIELD_ALIASES[field.field_key] || [])];
    return [...new Set(aliases.map(normalize).filter(Boolean))];
  }

  function compatibilityBonus(field, control) {
    const kind = field.value_kind;
    const type = control instanceof HTMLInputElement ? control.type.toLowerCase() : control.tagName.toLowerCase();
    if (field.field_key === 'email' && type === 'email') return 35;
    if (field.field_key === 'mobile' && type === 'tel') return 35;
    if (field.field_key === 'date_of_birth' && type === 'date') return 35;
    if (kind === 'number' && type === 'number') return 25;
    if (kind === 'select' && (type === 'select' || type === 'radio')) return 25;
    if (kind === 'bool' && (type === 'checkbox' || type === 'radio' || type === 'select')) return 25;
    return 0;
  }

  function score(field, control) {
    const text = descriptor(control);
    if (!text || MANUAL_PATTERN.test(text)) return -1000;
    if (field.field_key === 'name' && NEGATIVE_NAME_PATTERN.test(text)) return -500;
    let result = compatibilityBonus(field, control);
    for (const alias of aliasesFor(field)) {
      if (text === alias) result = Math.max(result, 130);
      else if (text.includes(alias)) result = Math.max(result, 82 + Math.min(alias.length, 28));
      else {
        const tokens = alias.split(' ').filter((token) => token.length > 2);
        const matching = tokens.filter((token) => text.includes(token)).length;
        if (matching && matching === tokens.length) result = Math.max(result, 55 + matching * 8);
      }
    }
    return result;
  }

  function isBlank(control) {
    if (control instanceof HTMLInputElement && (control.type === 'checkbox' || control.type === 'radio')) {
      if (control.type === 'radio' && control.name) {
        return !document.querySelector(`input[type="radio"][name="${CSS.escape(control.name)}"]:checked`);
      }
      return !control.checked;
    }
    return !String(control.value || '').trim();
  }

  function setNativeValue(control, value) {
    const prototype = control instanceof HTMLTextAreaElement
      ? HTMLTextAreaElement.prototype
      : control instanceof HTMLSelectElement
        ? HTMLSelectElement.prototype
        : HTMLInputElement.prototype;
    const setter = Object.getOwnPropertyDescriptor(prototype, 'value')?.set;
    if (setter) setter.call(control, value);
    else control.value = value;
    control.dispatchEvent(new Event('input', { bubbles: true }));
    control.dispatchEvent(new Event('change', { bubbles: true }));
  }

  function setNativeChecked(control, checked) {
    const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'checked')?.set;
    if (setter) setter.call(control, checked);
    else control.checked = checked;
    control.dispatchEvent(new Event('input', { bubbles: true }));
    control.dispatchEvent(new Event('change', { bubbles: true }));
  }

  function valueText(field) {
    if (field.value && typeof field.value === 'object') {
      const number = field.value.number ?? field.value.value ?? '';
      const unit = field.value.unit_code ?? '';
      const variant = field.value.variant && field.value.variant !== 'default' ? ` ${field.value.variant}` : '';
      return `${number} ${unit}${variant}`.trim();
    }
    if (typeof field.value === 'boolean') return field.value ? 'Yes' : 'No';
    return String(field.value ?? field.display ?? '').trim();
  }

  function desiredCandidates(field) {
    const values = [field.value, field.display, valueText(field)];
    if (typeof field.value === 'boolean') {
      values.push(field.value ? 'yes' : 'no', field.value ? 'true' : 'false', field.value ? '1' : '0');
    }
    const synonyms = {
      male: ['male', 'm', 'पुरुष', 'પુરુષ'],
      female: ['female', 'f', 'महिला', 'स्त्री', 'સ્ત્રી', 'મહિલા'],
      other: ['other', 'others', 'transgender'],
    };
    const normalizedValue = normalize(field.value);
    if (synonyms[normalizedValue]) values.push(...synonyms[normalizedValue]);
    return [...new Set(values.map(normalize).filter(Boolean))];
  }

  function highlight(control, tone = 'filled') {
    control.dataset.yojanamitraPortal = tone;
    control.style.setProperty('outline', tone === 'filled' ? '3px solid #10b981' : '3px solid #f59e0b', 'important');
    control.style.setProperty('outline-offset', '2px', 'important');
  }

  function selectOption(control, field) {
    const candidates = desiredCandidates(field);
    const options = [...control.options];
    let match = options.find((option) => candidates.includes(normalize(option.value)) || candidates.includes(normalize(option.textContent)));
    if (!match) {
      match = options.find((option) => candidates.some((candidate) => {
        const optionText = `${normalize(option.value)} ${normalize(option.textContent)}`;
        return candidate.length > 1 && optionText.includes(candidate);
      }));
    }
    if (!match) return false;
    setNativeValue(control, match.value);
    return true;
  }

  function fillRadio(control, field) {
    const group = control.name
      ? [...document.querySelectorAll(`input[type="radio"][name="${CSS.escape(control.name)}"]`)]
      : [control];
    const candidates = desiredCandidates(field);
    const match = group.find((radio) => {
      const text = `${normalize(radio.value)} ${descriptor(radio)}`;
      return candidates.some((candidate) => text === candidate || text.includes(candidate));
    });
    if (!match) return false;
    setNativeChecked(match, true);
    highlight(match);
    return true;
  }

  function fillControl(control, field, allowOverwrite = false) {
    if (control.readOnly) return 'manual';
    const type = control instanceof HTMLInputElement ? control.type.toLowerCase() : control.tagName.toLowerCase();
    if (type === 'password' || type === 'file' || MANUAL_PATTERN.test(descriptor(control))) return 'manual';
    if (!isBlank(control) && !allowOverwrite) {
      return control.dataset.yojanamitraPortal === 'filled' ? 'filled' : 'existing';
    }

    let success = false;
    if (control instanceof HTMLSelectElement) {
      success = selectOption(control, field);
    } else if (control instanceof HTMLInputElement && control.type === 'radio') {
      success = fillRadio(control, field);
    } else if (control instanceof HTMLInputElement && control.type === 'checkbox') {
      if (typeof field.value === 'boolean') {
        setNativeChecked(control, field.value);
        success = true;
      }
    } else {
      const nextValue = valueText(field);
      if (nextValue) {
        setNativeValue(control, nextValue);
        success = true;
      }
    }
    if (success) {
      highlight(control);
      control.dispatchEvent(new Event('blur', { bubbles: true }));
      return 'filled';
    }
    return 'unresolved';
  }

  function labelForIssue(control) {
    const text = labelsFor(control).map(normalize).find(Boolean) || descriptor(control);
    return (text || 'Required portal field').replace(/\s*\*+\s*/g, ' ').trim().slice(0, 120);
  }

  function isRequired(control) {
    if (control.required || control.getAttribute('aria-required') === 'true') return true;
    const label = labelsFor(control).join(' ');
    return /\*|\brequired\b/i.test(label);
  }

  function unresolvedPortalControls(controls, used) {
    const seenRadioNames = new Set();
    const unresolved = [];
    const manual = [];
    for (const control of controls) {
      if (used.has(control) || !isBlank(control)) continue;
      const text = descriptor(control);
      const type = control instanceof HTMLInputElement ? control.type.toLowerCase() : '';
      const isManual = type === 'password' || type === 'file' || MANUAL_PATTERN.test(text);
      if (!isRequired(control) && !isManual) continue;
      if (type === 'radio' && control.name) {
        if (seenRadioNames.has(control.name)) continue;
        seenRadioNames.add(control.name);
      }
      const issue = { control, label: labelForIssue(control), type };
      highlight(control, 'needs-input');
      if (isManual) manual.push(issue);
      else unresolved.push(issue);
    }
    return { unresolved, manual };
  }

  function scanAndFill() {
    if (!active || !plan) return;
    const controls = allControls();
    const used = new Set();
    const filled = [];
    const existing = [];
    const unresolvedPlan = [];
    const manualPlan = [];

    for (const field of plan.fields) {
      const ranked = controls
        .filter((control) => !used.has(control))
        .map((control) => ({ control, score: score(field, control) }))
        .filter((candidate) => candidate.score >= 60)
        .sort((a, b) => b.score - a.score);
      if (!ranked.length) {
        unresolvedPlan.push({ control: null, label: field.label, field });
        continue;
      }
      const best = ranked[0].control;
      used.add(best);
      const result = fillControl(best, field);
      if (result === 'filled') filled.push({ control: best, label: field.label, field });
      else if (result === 'existing') existing.push({ control: best, label: field.label, field });
      else if (result === 'manual') manualPlan.push({ control: best, label: field.label, field });
      else unresolvedPlan.push({ control: best, label: field.label, field });
    }

    const portalIssues = unresolvedPortalControls(controls, used);
    lastResults = {
      filled,
      existing,
      unresolved: [...unresolvedPlan, ...portalIssues.unresolved],
      manual: [...manualPlan, ...portalIssues.manual],
    };
    renderOverlay();
    chrome.runtime.sendMessage({
      type: 'YM_PORTAL_STATUS',
      status: {
        state: 'review_required',
        filled: filled.length,
        unresolved: lastResults.unresolved.length,
        manual: lastResults.manual.length,
      },
    });
  }

  function focusIssue(issue) {
    if (!issue.control) return;
    issue.control.scrollIntoView({ behavior: 'smooth', block: 'center' });
    issue.control.focus({ preventScroll: true });
    highlight(issue.control, 'needs-input');
  }

  function createElement(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function renderIssueList(container, title, issues, manual) {
    if (!issues.length) return;
    container.appendChild(createElement('p', 'ym-section-title', `${title} (${issues.length})`));
    const list = createElement('div', 'ym-issues');
    issues.slice(0, 10).forEach((issue, index) => {
      const row = createElement('div', 'ym-issue');
      row.dataset.issueIndex = String(index);
      const label = createElement('span', 'ym-issue-label', issue.label);
      row.appendChild(label);
      if (!manual && issue.control && !(issue.control instanceof HTMLSelectElement) && !['radio', 'checkbox'].includes(issue.type)) {
        const input = createElement('input', 'ym-answer');
        input.type = issue.type === 'number' ? 'number' : issue.type === 'date' ? 'date' : 'text';
        input.placeholder = 'Enter this detail';
        input.setAttribute('aria-label', `Answer for ${issue.label}`);
        const fillButton = createElement('button', 'ym-small-button', 'Fill');
        fillButton.type = 'button';
        fillButton.addEventListener('click', () => {
          const value = input.value.trim();
          if (!value) return;
          setNativeValue(issue.control, value);
          highlight(issue.control);
          scanAndFill();
        });
        row.append(input, fillButton);
      } else if (issue.control) {
        const goButton = createElement('button', 'ym-small-button', manual ? 'Complete manually' : 'Go to field');
        goButton.type = 'button';
        goButton.addEventListener('click', () => focusIssue(issue));
        row.appendChild(goButton);
      } else {
        row.appendChild(createElement('span', 'ym-issue-label', 'Find and fill manually'));
      }
      list.appendChild(row);
    });
    container.appendChild(list);
  }

  function ensureOverlay() {
    if (overlayHost) return;
    overlayHost = document.createElement('div');
    overlayHost.id = 'ym-portal-assistant-host';
    overlayHost.style.position = 'fixed';
    overlayHost.style.right = '18px';
    overlayHost.style.bottom = '18px';
    overlayHost.style.zIndex = '2147483647';
    overlayHost.style.width = '390px';
    overlayHost.style.maxWidth = 'calc(100vw - 36px)';
    document.documentElement.appendChild(overlayHost);
    shadow = overlayHost.attachShadow({ mode: 'open' });
    const style = document.createElement('style');
    style.textContent = `
      *{box-sizing:border-box} .ym-panel{font-family:Arial,sans-serif;color:#0f172a;background:#fff;border:1px solid #cbd5e1;border-radius:16px;box-shadow:0 18px 50px rgba(15,23,42,.28);overflow:hidden;max-height:min(650px,calc(100vh - 36px));display:flex;flex-direction:column}
      .ym-head{padding:15px 16px;background:linear-gradient(135deg,#0f172a,#123143);color:#fff}.ym-kicker{font-size:10px;letter-spacing:1.5px;text-transform:uppercase;color:#99f6e4;font-weight:800}.ym-title{font-size:17px;font-weight:800;margin:4px 0}.ym-scheme{font-size:12px;color:#cbd5e1}
      .ym-body{padding:14px 16px;overflow:auto}.ym-summary{display:grid;grid-template-columns:repeat(3,1fr);gap:7px}.ym-stat{background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:8px;text-align:center}.ym-stat b{display:block;font-size:18px}.ym-stat span{font-size:10px;color:#64748b}
      .ym-notice{font-size:11px;line-height:1.45;color:#92400e;background:#fffbeb;border:1px solid #fde68a;border-radius:9px;padding:9px;margin-top:10px}.ym-section-title{font-size:11px;font-weight:800;text-transform:uppercase;letter-spacing:.6px;color:#475569;margin:13px 0 6px}
      .ym-issues{display:grid;gap:6px}.ym-issue{border:1px solid #e2e8f0;border-radius:9px;padding:7px;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:7px;align-items:center}.ym-issue-label{font-size:12px;line-height:1.3;text-transform:capitalize}.ym-answer{grid-column:1/2;width:100%;border:1px solid #94a3b8;border-radius:7px;padding:7px;font-size:12px}.ym-small-button{border:1px solid #0f766e;background:#ecfdf5;color:#0f766e;border-radius:7px;padding:7px 9px;font-size:11px;font-weight:700;cursor:pointer}.ym-small-button:hover{background:#ccfbf1}
      .ym-actions{display:flex;gap:8px;padding:12px 16px;border-top:1px solid #e2e8f0;background:#f8fafc}.ym-action{flex:1;border:1px solid #cbd5e1;background:#fff;color:#334155;border-radius:8px;padding:9px;font-size:12px;font-weight:700;cursor:pointer}.ym-action.primary{background:#0f766e;border-color:#0f766e;color:#fff}.ym-action.stop{flex:0 0 auto;color:#be123c}.ym-complete{font-size:12px;color:#047857;background:#ecfdf5;border:1px solid #a7f3d0;border-radius:9px;padding:9px;margin-top:10px}
      @media(max-width:500px){.ym-panel{max-height:calc(100vh - 20px)}#ym-portal-assistant-host{right:10px!important;bottom:10px!important;max-width:calc(100vw - 20px)!important}}
    `;
    shadow.appendChild(style);
  }

  function renderOverlay() {
    ensureOverlay();
    const oldPanel = shadow.querySelector('.ym-panel');
    if (oldPanel) oldPanel.remove();
    const panel = createElement('section', 'ym-panel');
    panel.setAttribute('aria-label', 'YojanaMitra Portal Assistant');
    const head = createElement('header', 'ym-head');
    head.append(
      createElement('div', 'ym-kicker', 'Supervised form filling'),
      createElement('div', 'ym-title', 'YojanaMitra Portal Assistant'),
      createElement('div', 'ym-scheme', `${plan.scheme_code} · ${plan.scheme_name}`),
    );
    const body = createElement('div', 'ym-body');
    const summary = createElement('div', 'ym-summary');
    for (const [value, label] of [
      [lastResults.filled.length, 'Filled'],
      [lastResults.unresolved.length, 'Need details'],
      [lastResults.manual.length, 'Manual steps'],
    ]) {
      const stat = createElement('div', 'ym-stat');
      stat.append(createElement('b', '', String(value)), createElement('span', '', label));
      summary.appendChild(stat);
    }
    body.appendChild(summary);
    body.appendChild(createElement(
      'div',
      'ym-notice',
      'Review every value. YojanaMitra never enters Aadhaar/OTP/passwords, solves CAPTCHA, uploads documents, e-signs or clicks the final Submit button.',
    ));
    if (!lastResults.unresolved.length && !lastResults.manual.length) {
      body.appendChild(createElement('div', 'ym-complete', 'Matching fields are filled. Review the complete government form before submitting it yourself.'));
    }
    renderIssueList(body, 'Details needed from you', lastResults.unresolved, false);
    renderIssueList(body, 'Always complete yourself', lastResults.manual, true);
    if (lastResults.existing.length) {
      body.appendChild(createElement('p', 'ym-section-title', `Existing values left unchanged (${lastResults.existing.length})`));
    }

    const actions = createElement('footer', 'ym-actions');
    const rescan = createElement('button', 'ym-action primary', 'Re-scan form');
    rescan.type = 'button';
    rescan.addEventListener('click', scanAndFill);
    const stop = createElement('button', 'ym-action stop', 'Stop');
    stop.type = 'button';
    stop.addEventListener('click', () => {
      active = false;
      mutationObserver?.disconnect();
      document.querySelectorAll('[data-yojanamitra-portal]').forEach((control) => {
        control.style.removeProperty('outline');
        control.style.removeProperty('outline-offset');
        delete control.dataset.yojanamitraPortal;
      });
      chrome.runtime.sendMessage({ type: 'YM_CLEAR_PORTAL_PLAN' });
      overlayHost?.remove();
    });
    actions.append(rescan, stop);
    panel.append(head, body, actions);
    shadow.appendChild(panel);
  }

  function scheduleScan() {
    if (!active) return;
    clearTimeout(scanTimer);
    scanTimer = setTimeout(scanAndFill, 700);
  }

  chrome.runtime.sendMessage({ type: 'YM_GET_PORTAL_PLAN' }, (response) => {
    if (chrome.runtime.lastError || !response?.ok || !response.plan) return;
    plan = response.plan;
    scanAndFill();
    mutationObserver = new MutationObserver((records) => {
      if (overlayHost && records.every((record) => overlayHost.contains(record.target))) return;
      scheduleScan();
    });
    mutationObserver.observe(document.documentElement, { childList: true, subtree: true });
  });
})();
