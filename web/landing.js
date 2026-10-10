'use strict';
const $ = id => document.getElementById(id);
const motionOK = typeof matchMedia === 'function' ? !matchMedia('(prefers-reduced-motion: reduce)').matches : true;
const header = $('site-header');
const loginCard = $('acceso');
let scheduled = false;
function onScroll(){
  if(scheduled)return;
  scheduled = true;
  requestAnimationFrame(() => {
    const y = window.scrollY;
    if(header){header.classList.toggle('scrolled', y > 18);}
    if(motionOK){
      const heroPhoto = document.querySelector('.hero-photo');
      if(heroPhoto){heroPhoto.style.setProperty('--parallax', Math.min(y * .1, 42) + 'px');}
      if(loginCard){loginCard.classList.toggle('fading', y > 90 && y < 440);}
    }
    scheduled = false;
  });
}
addEventListener('scroll', onScroll, {passive:true});
onScroll();
const menu = $('menu-toggle');
const siteNav = $('site-nav');
if(menu && siteNav){
  menu.addEventListener('click', () => {
    const open = menu.getAttribute('aria-expanded') !== 'true';
    menu.setAttribute('aria-expanded', String(open));
    menu.setAttribute('aria-label', open ? 'Cerrar menú' : 'Abrir menú');
    siteNav.classList.toggle('open', open);
  });
  document.querySelectorAll('#site-nav a').forEach(link => link.addEventListener('click', () => {
    menu.setAttribute('aria-expanded','false');
    menu.setAttribute('aria-label','Abrir menú');
    siteNav.classList.remove('open');
  }));
}
if(motionOK && 'IntersectionObserver' in window){
  const observer = new IntersectionObserver(entries => entries.forEach(entry => {
    if(entry.isIntersecting){entry.target.classList.add('is-visible');observer.unobserve(entry.target);}
  }), {threshold:.08});
  document.querySelectorAll('.reveal').forEach(el => observer.observe(el));
}else document.querySelectorAll('.reveal').forEach(el => el.classList.add('is-visible'));
const year = $('year');
if(year){year.textContent = String(new Date().getFullYear());}
const showPasswordButton = $('show-password');
if(showPasswordButton){
  showPasswordButton.addEventListener('click', () => {
    const input = $('login-password');
    if(!input)return;
    const visible = input.type === 'text';
    input.type = visible ? 'password' : 'text';
    showPasswordButton.textContent = visible ? 'Ver' : 'Ocultar';
    showPasswordButton.setAttribute('aria-label', visible ? 'Ver contraseña' : 'Ocultar contraseña');
    showPasswordButton.setAttribute('aria-pressed', String(!visible));
  });
}
const loginForm = $('landing-login');
if(loginForm){
  loginForm.addEventListener('submit', async event => {
    event.preventDefault();
    const form = event.currentTarget;
    if(!form.reportValidity())return;
    const button = form.querySelector('[type=submit]');
    const status = $('login-status');
    if(!button || !status)return;
    button.disabled = true;
    button.textContent = 'Iniciando sesión…';
    status.textContent = '';
    try{
      const email = form.elements.namedItem('email');
      const password = form.elements.namedItem('password');
      if(!email || !password)throw new Error('El acceso aún no está conectado en este sitio.');
      const response = await fetch('/api/v1/auth/web/login', {method:'POST',credentials:'same-origin',redirect:'error',signal:AbortSignal.timeout(30000),headers:{'Content-Type':'application/json'},body:JSON.stringify({email:email.value.trim(),password:password.value})});
      if(!response.ok){
        if([404,405,503].includes(response.status))throw new Error('El acceso aún no está conectado en este sitio.');
        if(response.status===429)throw new Error('Demasiados intentos. Espera un momento.');
        throw new Error('No se pudo iniciar sesión. Revisa tus datos e inténtalo nuevamente.');
      }
      const result = await response.json().catch(() => null);
      if(!result?.access_token)throw new Error('El acceso aún no está conectado en este sitio.');
      password.value = '';
      status.textContent = 'Sesión iniciada. Abriendo tu cuenta…';
      const invitation=new URLSearchParams(location.hash.slice(1)).get('invitacion');
      const origin=new URLSearchParams(location.search).get('origen')==='simulado'?'?origen=simulado':'';
      location.assign(invitation?'/web/invitacion#token='+encodeURIComponent(invitation):'/dashboard'+origin);
    }catch(error){
      status.textContent = error instanceof TypeError ? 'El acceso aún no está conectado en este sitio.' : error.message;
      button.disabled = false;
      button.innerHTML = 'Iniciar sesión <span aria-hidden="true">→</span>';
    }
  });
}
const contactForm = $('contact-form');
if(contactForm){
  contactForm.addEventListener('submit', async event => {
    event.preventDefault();
    const form = event.currentTarget;
    if(!form.reportValidity())return;
    const data = new FormData(form);
    const message = `Contacto Yaku Insight\nNombre: ${data.get('nombre')}\nEmpresa: ${data.get('empresa') || '—'}\nCorreo: ${data.get('email')}\nTeléfono: ${data.get('telefono') || '—'}\n\n${data.get('mensaje')}`;
    const status = $('contact-status');
    if(!status)return;
    try{
      await navigator.clipboard.writeText(message);
      status.textContent = 'Mensaje copiado. Puedes pegarlo en tu correo o aplicación de mensajería.';
    }catch{
      status.textContent = 'No se pudo copiar automáticamente. Selecciona y copia el texto que aparece abajo.';
      let preview = $('contact-preview');
      if(!preview){preview = document.createElement('textarea');preview.id = 'contact-preview';preview.readOnly = true;status.after(preview);}
      preview.value = message;
      preview.focus();preview.select();
    }
  });
}
