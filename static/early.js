document.documentElement.classList.add('js');
try {
  // The castle gates open only once per visit.
  if (sessionStorage.getItem('gate')) document.documentElement.classList.add('no-gate');
  else sessionStorage.setItem('gate', '1');
} catch (e) {}
