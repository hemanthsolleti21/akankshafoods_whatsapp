window.currentTemplate = null;

function setFieldError(elementId, message) {
  const el = document.getElementById(elementId);
  if (!el) return;

  const target = el.tagName === 'SELECT' ? el.parentElement : el;
  target.classList.add('error-field');

  let errorMsg = el.parentElement.querySelector('.error-text');
  if (!errorMsg) {
    errorMsg = document.createElement('div');
    errorMsg.className = 'error-text';
    el.parentElement.appendChild(errorMsg);
  }
  errorMsg.textContent = message;
  errorMsg.style.display = 'block';

  const removeError = () => {
    target.classList.remove('error-field');
    if (errorMsg) errorMsg.style.display = 'none';
    el.removeEventListener('input', removeError);
    el.removeEventListener('change', removeError);
  };
  el.addEventListener('input', removeError);
  el.addEventListener('change', removeError);
}

function getBubbleImageUrl() {
  const t = window.currentTemplate;
  if (!t || !t.variables || !t.variable_type) return '';
  for (const v of t.variables) {
    if ((t.variable_type[v] || {}).type === 'image') {
      const el = document.getElementById('var_' + v);
      if (el && el.value.trim()) return el.value.trim();
    }
  }
  return '';
}

function rebuildBubble() {
  const body = document.getElementById('phoneBody');
  const t = window.currentTemplate;
  if (!t) return;
  const now = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  const imgUrl = getBubbleImageUrl();
  body.innerHTML = `
    <div class="bubble">
      ${imgUrl ? `<div style="margin:-12px -12px 10px -12px;overflow:hidden;border-radius:8px 8px 0 0;"><img src="${imgUrl}" alt="Preview" style="width:100%;max-height:180px;display:block;object-fit:contain;background:#f0f0f0;" onerror="this.parentElement.style.display='none'" /></div>` : ''}
      <div class="bubble-text">${t.body.replace(/\n/g, '<br>')}</div>
      <div class="bubble-time">${now} ✓✓</div>
    </div>
  `;
}

function updateTemplatePreview() {

  const templateId = document.getElementById('templateSelect').value;
  const body = document.getElementById('phoneBody');
  if (!templateId) {
    body.innerHTML = `
      <div class="preview-empty">
        Select a template to preview
      </div>
    `;

    document.getElementById(
      'dynamicVariablesContainer'
    ).style.display = 'none';

    window.currentTemplate = null;

    return;
  }

  fetch('/api/whatsapp/templates/' + templateId)
    .then(res => {
      if (!res.ok) {
        throw new Error('Template not found');
      }
      return res.json();
    })
    .then(template => {
      window.currentTemplate = template;

      const container =
        document.getElementById(
          'dynamicVariablesContainer'
        );

      const form =
        document.getElementById(
          'variablesForm'
        );

      form.innerHTML = '';

      // Rebuild bubble AFTER form is cleared so old image URL is gone
      rebuildBubble();

      if (
        template.variables &&
        template.variables.length > 0
      ) {

        container.style.display = 'block';

        template.variables.forEach(varName => {
          const varType = template.variable_type && template.variable_type[varName] ? template.variable_type[varName].type : 'text';
          const div = document.createElement('div');
          div.className = 'field-group';
          div.style.marginBottom = '12px';
          const label = document.createElement('label');
          label.className = 'field-label';
          let labelText = varName + ' (' + varType + ')';
          if (varName === 'header_1' && varType === 'image') {
            labelText = 'Attachment Image (JPEG, JPG)';
          }
          label.innerHTML = labelText + ' <span class="required">*</span>';
          div.appendChild(label);
          if (varType === 'image') {
            const urlInput = document.createElement('input');
            urlInput.type = 'text';
            urlInput.className = 'field-input dynamic-var-val';
            urlInput.id = 'var_' + varName;
            urlInput.placeholder = 'Paste public image URL';
            urlInput.addEventListener('input', () => { rebuildBubble(); });
            div.appendChild(urlInput);
            const uploadLabel = document.createElement('div');
            uploadLabel.style.cssText = 'font-size:11px;color:var(--muted);margin:6px 0 4px';
            uploadLabel.textContent = 'Or upload image:';
            div.appendChild(uploadLabel);
            const fileInput = document.createElement('input');
            fileInput.type = 'file';
            fileInput.accept = 'image/*';
            fileInput.className = 'field-input';
            fileInput.style.fontSize = '12px';
            fileInput.addEventListener('change', async (e) => {
              if (e.target.files.length > 0) {
                const formData = new FormData();
                formData.append('file', e.target.files[0]);
                fileInput.disabled = true;
                try {
                  const res = await fetch('/api/whatsapp/upload-media', {
                    method: 'POST',
                    body: formData
                  });
                  const data = await res.json();
                  urlInput.value = data.url;
                  rebuildBubble();
                  showToast('✅ Image uploaded successfully');
                } catch {
                  showToast('❌ Image upload failed');
                } finally {
                  fileInput.disabled = false;
                }
              }
            });
            div.appendChild(fileInput);
          } else {
            const textInput = document.createElement('input');
            textInput.type = 'text';
            textInput.className = 'field-input dynamic-var-val';
            textInput.id = 'var_' + varName;
            textInput.placeholder = 'Enter ' + varName;
            div.appendChild(textInput);
          }
          form.appendChild(div);
        });
      } else {
        container.style.display = 'none';
      }
    }).catch(() => {
      body.innerHTML = `
        <div class="preview-empty">
          Error loading template
        </div>
      `;

      document.getElementById(
        'dynamicVariablesContainer'
      ).style.display = 'none';

      window.currentTemplate = null;
    });
}

function loadTemplates() {

  fetch('/api/whatsapp/templates')

    .then(res => res.json())

    .then(templates => {

      const templateSelect =
        document.getElementById(
          'templateSelect'
        );

      templateSelect.innerHTML =
        '<option value="">Choose a template...</option>';

      templates.forEach(template => {

        const option =
          document.createElement('option');

        option.value =
          template.id;

        option.textContent =
          template.name;

        templateSelect.appendChild(option);
      });
    })

    .catch(() => {

      document.getElementById(
        'templateSelect'
      ).innerHTML =
        '<option value="">Unable to load templates</option>';
    });
}

function loadNumbers() {

  const display = document.getElementById('senderNumberDisplay');
  const hidden = document.getElementById('senderNumber');

  display.textContent = 'Loading...';

  fetch('/api/whatsapp/numbers')

    .then(res => res.json())

    .then(numbers => {

      if (numbers && numbers.length > 0) {
        const n = numbers[0];
        const label = n.number === n.label
          ? n.number
          : n.label + ' (' + n.number + ')';
        display.textContent = label;
        hidden.value = n.number;
      } else {
        display.textContent = 'No sender number configured';
        hidden.value = '';
      }
    })

    .catch(() => {
      display.textContent = 'Failed to load sender number';
      hidden.value = '';
    });
}

document.addEventListener(
  'DOMContentLoaded',
  () => {

    loadNumbers();

    loadTemplates();

    // Setup CSV/TXT File Input Listener
    const csvFileInput = document.getElementById('csvFileInput');
    const csvFileName = document.getElementById('csvFileName');
    const mobileNumbersTextarea = document.getElementById('mobileNumbers');

    if (csvFileInput) {
      csvFileInput.addEventListener('change', (e) => {
        const file = e.target.files[0];
        if (!file) {
          csvFileName.textContent = 'No file chosen';
          return;
        }

        csvFileName.textContent = file.name;

        const formData = new FormData();
        formData.append('file', file);

        showToast('Parsing file...');

        fetch('/api/whatsapp/upload-csv', {
          method: 'POST',
          body: formData
        })
          .then(res => {
            if (!res.ok) {
              return res.json().then(err => {
                throw new Error(err.detail || 'Failed to parse file');
              });
            }
            return res.json();
          })
          .then(data => {
            if (data.success && data.numbers && data.numbers.length > 0) {
              const existingVal = mobileNumbersTextarea.value.trim();
              const existingNumbers = existingVal ? existingVal.split(',').map(n => n.trim()).filter(Boolean) : [];
              const combined = [...new Set([...existingNumbers, ...data.numbers])];
              mobileNumbersTextarea.value = combined.join(', ');
              showToast(`Loaded ${data.numbers.length} number(s) from ${file.name}`);
            } else {
              showToast(`No valid mobile numbers found in ${file.name}`);
            }
          })
          .catch(err => {
            showToast(`Error: ${err.message}`);
          })
          .finally(() => {
            csvFileInput.value = '';
          });
      });
    }
  }
);

function doReview() {

  const nums =
    document.getElementById(
      'mobileNumbers'
    ).value.trim();

  const sender =
    document.getElementById(
      'senderNumber'
    ).value;

  const templateId =
    document.getElementById(
      'templateSelect'
    ).value;

  if (!nums || !templateId) {
    let hasErr = false;
    if (!nums) {
      setFieldError('mobileNumbers', 'Mobile numbers are required');
      hasErr = true;
    }
    if (!templateId) {
      setFieldError('templateSelect', 'Please select a template');
      hasErr = true;
    }
    if (hasErr) {
      showToast('Please fill all required fields.');
      return;
    }
  }

  const variables = {};

  let missingVars = [];

  document.querySelectorAll(
    '.dynamic-var-val'
  ).forEach(input => {

    const varName =
      input.id.replace('var_', '');

    if (input.value) {

      variables[varName] =
        input.value;

    } else {

      missingVars.push(varName);
    }
  });

  if (missingVars.length > 0) {
    const t = window.currentTemplate;
    missingVars.forEach(v => {
      const varType = t && t.variable_type && t.variable_type[v] ? t.variable_type[v].type : 'text';
      const errMsg = varType === 'image' ? 'Image is required' : 'This field is required';
      setFieldError('var_' + v, errMsg);
    });
    return;
  }

  window.currentVariables =
    variables;

  const recipientCount =
    nums
      .split(',')
      .map(n => n.trim())
      .filter(Boolean)
      .length;

  fetch('/api/whatsapp/templates/' + templateId)

    .then(res => res.json())

    .then(template => {

      document.getElementById(
        'revBody'
      ).innerHTML = `

        <table class="review-table">

          <tr>
            <td>Sender</td>
            <td>${sender}</td>
          </tr>

          <tr>
            <td>Recipients</td>

            <td>

              <span class="tag-valid">
                ✓ ${recipientCount} Numbers
              </span>

              <div class="review-numbers">
                ${nums}
              </div>

            </td>

          </tr>

          <tr>
            <td>Template</td>
            <td>${template.name}</td>
          </tr>

          <tr>
            <td>Message Preview</td>
            <td style="background-color: #064e3b; background-image: url('https://user-images.githubusercontent.com/15075759/28719144-86dc0f70-73b1-11e7-911d-60d70fcded21.png'); border-radius: 8px; padding: 16px;">
              <div class="bubble">
                ${getBubbleImageUrl() ? `<div style="margin:-12px -12px 10px -12px;overflow:hidden;border-radius:8px 8px 0 0;"><img src="${getBubbleImageUrl()}" alt="Preview" style="width:100%;max-height:180px;display:block;object-fit:cover;background:#f0f0f0;" onerror="this.parentElement.style.display='none'" /></div>` : ''}
                <div class="bubble-text">${template.body.replace(/\n/g, '<br>')}</div>
              </div>
            </td>
          </tr>
        </table>
      `;

      document.getElementById(
        'revModal'
      ).classList.add('active');
    })

    .catch(() => {

      showToast(
        'Error loading template.'
      );
    });
}

function closeRev() {

  document.getElementById(
    'revModal'
  ).classList.remove('active');
}

function doSend() {

  const nums =
    document.getElementById(
      'mobileNumbers'
    ).value.trim();

  const sender =
    document.getElementById(
      'senderNumber'
    ).value;

  const templateId =
    document.getElementById(
      'templateSelect'
    ).value;

  if (!nums || !templateId) {

    showToast(
      'Please fill all required fields.'
    );

    return;
  }

  const numbers =
    nums
      .split(',')
      .map(n => n.trim())
      .filter(Boolean);

  const payload = {

    mobile_numbers: numbers,

    sender: sender,

    template_id: templateId,

    variables:
      window.currentVariables || {}
  };

  fetch('/api/whatsapp/send', {

    method: 'POST',

    headers: {
      'Content-Type': 'application/json'
    },

    body: JSON.stringify(payload)
  })

    .then(async res => {
      const result = await res.json();
      console.log('[doSend] HTTP', res.status, result);

      // FastAPI raises HTTPException -> { detail: "..." }
      // Our service returns SendMessageResponse -> { success, message, ... }
      const errMsg = result.detail || result.message || JSON.stringify(result);

      if (res.ok && result.success) {
        closeRev();
        showToast(`✅ ${result.message}`);
        document.getElementById('mobileNumbers').value = '';
        document.getElementById('templateSelect').value = '';
        updateTemplatePreview();
      } else {
        showToast(`❌ ${errMsg}`);
      }
    })

    .catch(err => {
      console.error('[doSend] network error', err);
      showToast(`Network error: ${err.message}`);
    });
}

function showToast(msg) {

  const t =
    document.getElementById(
      'toast'
    );

  t.innerHTML = msg;

  t.classList.add(
    'show'
  );

  setTimeout(() => {

    t.classList.remove(
      'show'
    );

  }, 3000);
}

//  Scheduler (Redirects to Logs Page)
async function doSchedule() {
  const nums = document.getElementById('mobileNumbers').value.trim();
  const sender = document.getElementById('senderNumber').value;
  const templateId = document.getElementById('templateSelect').value;

  if (!nums || !templateId) {
    if (!nums) setFieldError('mobileNumbers', 'Mobile numbers are required');
    if (!templateId) setFieldError('templateSelect', 'Please select a template');
    showToast('Please enter mobile numbers and select a template first.');
    return;
  }

  const variables = {};
  let missingVars = [];
  document.querySelectorAll('.dynamic-var-val').forEach(input => {
    const varName = input.id.replace('var_', '');
    if (input.value) { variables[varName] = input.value; }
    else { missingVars.push(varName); }
  });
  if (missingVars.length > 0) {
    missingVars.forEach(v => {
      setFieldError('var_' + v, 'This variable is required');
    });
    showToast('Please fill in all template variables: ' + missingVars.join(', '));
    return;
  }

  const numbers = nums.split(',').map(n => n.trim()).filter(Boolean);

  const payload = {
    mobile_numbers: numbers,
    sender: sender,
    template_id: templateId,
    variables: variables
  };

  showToast('⏳ Creating schedule...');

  try {
    const res = await fetch('/api/scheduler/schedule', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      showToast('❌ ' + (data.detail || 'Failed to create schedule.'));
      return;
    }
    document.getElementById('mobileNumbers').value = '';
    document.getElementById('templateSelect').value = '';
    if (document.getElementById('csvFileInput')) document.getElementById('csvFileInput').value = '';
    if (document.getElementById('csvFileName')) document.getElementById('csvFileName').textContent = 'No file chosen';
    updateTemplatePreview();

    closeRev();

    window.location.href = '/logs?job_id=' + data.job_id;
  } catch (err) {
    showToast('Network error: ' + err.message);
  }
}