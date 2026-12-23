// The checked-in Studio bundle predates the React link. Skip this fallback
// when the rebuilt navigation already includes the inspection tool.
function attachInspection() {
  const menu = document.querySelector('aside[aria-label="Main navigation"]')
  if (!menu || menu.querySelector('a[href="/inspection.html"]')) return
  const link = document.createElement('a')
  link.href = '/inspection.html'
  link.target = '_blank'
  link.rel = 'noopener'
  link.style.cssText = 'color:inherit;padding:12px;display:block'
  link.textContent = 'PCB inspection ↗'
  menu.querySelector('footer')?.before(link)
}
new MutationObserver(attachInspection).observe(document.getElementById('root'),{childList:true,subtree:true})
attachInspection()
