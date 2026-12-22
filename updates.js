// Control Center only. Release notes are plain text, never markup.
function showUpdates(page, call) {
  page.innerHTML = `<div id="updates">
    <article class="launch">
      <small>VECTOR LIVE · WINDOWS X64</small>
      <h2 id="updateTitle">Software updates</h2>
      <div id="updateStatus" role="status">Reading update settings…</div>
      <p id="updateLast"></p>
      <progress hidden id="updateProgress" aria-label="Installer download"></progress>
      <div class="updateRow">
        <button id="checkUpdate" disabled>Check for updates</button>
        <button class="primary" id="getUpdate" hidden>Download</button>
        <button class="primary" id="installUpdate" hidden>Exit and install</button>
        <button id="discardUpdate" hidden>Discard</button>
      </div>
      <div id="noteBox" hidden><h3>Release notes</h3><p id="updateNotes"></p></div>
    </article>
    <article><h2>Update preferences</h2>
      <div class="updateRow">
        <label>Channel <select id="updateChannel" disabled><option value="stable">Stable</option><option value="beta">Beta · opt in</option></select></label>
        <label><input id="updateAuto" type="checkbox" disabled><span id="autoLabel">Check at startup, at most once a day</span></label>
      </div>
      <p id="updatePolicy">Checks contact GitHub Releases. Beta builds are previews. Downloads and installation always require your approval.</p>
    </article>
    <article><details><summary>Backup and recovery</summary>
      <p>Close Vector before backing up the full %LOCALAPPDATA%\\Vector Live folder and any portable copy. Configuration exports omit recordings, launch settings and credentials.</p>
      <p>If verification fails, discard the download and check again. After an upgrade, keep the previous version installed. Restoring saves newer data separately in Recovery. See TROUBLESHOOTING.md.</p>
      <p id="restoreState" hidden></p>
      <button id="recoverProfile" hidden>Restore previous profile</button>
    </details></article></div>`
  const root = page.querySelector('#updates')
  const el = id => root.querySelector('#'+id)
  let state, timer, pending = false
  function draw(s) {
    state = s
    const blocked = s.busy || s.launching || pending
    el('updateTitle').textContent = 'Vector Live '+s.version+(s.tag ? '  →  '+s.tag : '')
    el('updateStatus').textContent = s.paused && !s.github ? 'Exit Star Citizen and wait for game detection before installing.' : s.message
    el('updateLast').textContent = s.checked ? 'Last checked '+new Date(s.checked*1000).toLocaleString() : 'No completed check for this channel'
    el('checkUpdate').disabled = blocked || !s.enabled
    el('updateChannel').disabled = el('updateAuto').disabled = blocked || !s.configurable
    el('updateChannel').value = s.channel
    el('updateAuto').checked = s.auto
    if (s.github) {
      el('autoLabel').textContent = 'Automatically download updates at startup and every six hours'
      el('updatePolicy').textContent = 'Vector checks GitHub Releases and compares downloads with GitHub’s checksum. Installers are unsigned. Close Vector and the game before running setup yourself.'
      el('installUpdate').textContent = 'Open download folder'
    }
    el('noteBox').hidden = !s.tag
    el('updateNotes').textContent = s.notes || ''
    el('getUpdate').hidden = !s.tag || s.ready
    el('getUpdate').textContent = 'Download · '+Math.ceil((s.size||0)/1048576)+' MiB'
    el('discardUpdate').hidden = !s.tag
    el('getUpdate').disabled = el('discardUpdate').disabled = blocked
    el('installUpdate').hidden = !s.ready
    el('installUpdate').disabled = blocked || (!s.github && s.paused)
    el('recoverProfile').hidden = !s.rollback
    el('restoreState').hidden = !s.rollback || !s.restorePaused
    el('restoreState').textContent = 'Exit Star Citizen and wait for game detection before restoring.'
    el('recoverProfile').disabled = blocked || s.restorePaused
    el('recoverProfile').textContent = 'Exit and restore · '+(s.rollback || '')
    const bar = el('updateProgress')
    bar.hidden = !s.busy
    if (s.size && s.received && !s.ready) {
      bar.max = s.size
      bar.value = s.received
    } else bar.removeAttribute('value')
  }
  async function send(op,extra={}) {
    if (pending || !root.isConnected) return
    clearTimeout(timer)
    pending = true
    if (state && op !== 'status') draw(state)
    try {
      const next = await call('updates',{op,...extra})
      pending = false
      if (!root.isConnected) return
      draw(next)
      if (!next.launching && (next.busy || next.ready || next.rollback || next.github && next.auto))
        timer = setTimeout(()=>send('status'),next.busy ? 500 : 2000)
    } catch {
      pending = false
      if (state) draw(state)
      el('updateStatus').textContent = 'Update status unavailable. Reconnecting to Vector…'
      timer = setTimeout(()=>send('status'),2500)
    }
  }
  function settings() {
    const channel = el('updateChannel').value
    if (channel !== state.channel && state.tag && !confirm('Change channel and discard the selected update?')) return draw(state)
    send('settings',{channel,auto:el('updateAuto').checked})
  }
  el('updateChannel').onchange = el('updateAuto').onchange = settings
  el('checkUpdate').onclick = ()=>send('check')
  el('getUpdate').onclick = ()=>send('download',{tag:state.tag})
  el('discardUpdate').onclick = ()=>send('discard')
  el('recoverProfile').onclick = ()=>{
    if (confirm('Exit Vector and restore the pre-upgrade profile? Close Star Citizen first. New data will be kept separately in Recovery. Open the previous version from Start afterward.'))
      send('restore',{confirm:true})
  }
  el('installUpdate').onclick = ()=>{
    if (state.github) return send('show',{tag:state.tag})
    if (confirm('Exit Vector and open the '+state.tag+' installer? Close the game and back up your profile first.'))
      send('install',{tag:state.tag,confirm:true})
  }
  send('status')
}
