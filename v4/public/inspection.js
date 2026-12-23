function compare({unit,reading,low,high}) {
  if (![unit,reading,low,high].some(Boolean)) return null
  if (!unit.trim() || [reading,low,high].some(v=>!v.trim() || !Number.isFinite(Number(v))) ||
      Number(low)>Number(high)) throw Error('Enter a unit, reading and ordered limits.')
  const outside = Number(reading)<Number(low) || Number(reading)>Number(high)
  return {outside, text:reading+' '+unit+' · expected '+low+' to '+high+' '+unit+
    (outside ? ' · Outside range' : ' · Within range')}
}

const $ = id=>document.getElementById(id)
const form = $('entry'), board = $('board'), photo = $('photo')
const notes = []
function mark(x,y,title,draft=false) {
  const pin = document.createElement('span')
  pin.className = draft ? 'pin draft' : 'pin'
  pin.style.left = x + '%'
  pin.style.top = y + '%'
  pin.textContent = title
  board.append(pin)
}
function preview() {
  board.querySelector('.draft')?.remove()
  const {x,y} = form.elements
  if (x.value && y.value && x.validity.valid && y.validity.valid) mark(x.value,y.value,'+',true)
}
function render() {
  board.querySelectorAll('.pin').forEach(el=>el.remove())
  $('list').replaceChildren()
  notes.forEach(({part,note,x,y,measurement},i)=>{
    mark(x,y,i+1)
    const item = document.createElement('li')
    item.textContent = part+' · ('+x+'%, '+y+'%)\n'+note+'\n'+(measurement ? measurement.text+'\n' : '')
    const remove = document.createElement('button')
    remove.type = 'button'
    remove.textContent = 'Remove #'+(i+1)
    remove.onclick = ()=>{notes.splice(i,1);render()}
    item.append(remove)
    $('list').append(item)
  })
  $('summary').textContent = notes.length+' observations · '+notes.filter(n=>n.measurement?.outside).length+' outside range'
  $('print').disabled = !notes.length
  preview()
}
$('file').onchange = async e=>{
  const file = e.target.files[0]
  if (!file) return
  e.target.value = ''
  $('error').textContent = ''
  if (file.size>8000000 || !['image/png','image/jpeg'].includes(file.type)) {
    $('error').textContent = 'Choose a JPEG or PNG up to 8 MB.'
    return
  }
  $('file').disabled = true
  const url = URL.createObjectURL(file)
  try {
    const test = new Image()
    test.src = url
    await test.decode()
    if (test.naturalWidth*test.naturalHeight>20000000) throw Error()
    photo.src = url
    $('name').textContent = file.name
    board.hidden = $('clear').hidden = $('add').disabled = false
  } catch {
    URL.revokeObjectURL(url)
    $('file').disabled = false
    $('error').textContent = 'Unreadable image or larger than 20 megapixels.'
  }
}
$('clear').onclick = ()=>{
  if (notes.length && !confirm('Discard this board and all observations?')) return
  URL.revokeObjectURL(photo.src)
  photo.removeAttribute('src')
  board.hidden = $('clear').hidden = $('add').disabled = true
  $('file').disabled = false
  $('name').textContent = 'No board loaded'
  $('validation').textContent = ''
  notes.length = 0
  form.reset()
  render()
}
board.onclick = event=>{
  const rect = board.getBoundingClientRect()
  form.elements.x.value = (100*(event.clientX-rect.left)/rect.width).toFixed(1)
  form.elements.y.value = (100*(event.clientY-rect.top)/rect.height).toFixed(1)
  preview()
}
form.oninput = preview
form.onsubmit = e=>{
  e.preventDefault()
  if (board.hidden) return
  const data = Object.fromEntries(new FormData(form))
  try {
    if (!data.part.trim() || !data.note.trim()) throw Error('Add a reference and observation.')
    notes.push({...data,measurement:compare(data)})
    $('validation').textContent = ''
    form.reset()
    render()
  } catch (err) { $('validation').textContent = err.message }
}
$('print').onclick = ()=>window.print()
