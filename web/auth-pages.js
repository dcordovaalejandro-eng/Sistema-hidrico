'use strict';

const authNotice=(message,error=false)=>{const notice=document.getElementById('notice');if(notice){notice.textContent=message;notice.className=error?'error':'';}};
async function authRequest(path,body){
  const response=await fetch('/api/v1'+path,{method:'POST',credentials:'same-origin',redirect:'error',signal:AbortSignal.timeout(30000),headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  if(!response.ok){const detail=await response.json().catch(()=>({}));throw new Error(detail.mensaje||({409:'La cuenta o solicitud ya existe.',422:'Revisa los campos ingresados.',429:'Demasiados intentos. Espera antes de volver a intentar.',503:'El envío de correo no está disponible.'})[response.status]||'No se pudo completar la solicitud.');}
  return response.status===204?null:response.json();
}
function strength(value){if(!value)return [0,'Escribe al menos 8 caracteres.'];if(value.length<8)return [1,'Muy corta'];let score=1;if(value.length>=12)score++;if(/[a-z]/.test(value)&&/[A-Z]/.test(value))score++;if(/\d/.test(value)&&/[^A-Za-z0-9]/.test(value))score++;return [score,['','Básica','Aceptable','Buena','Fuerte'][score]];}
function enhancePasswords(){document.querySelectorAll('input[autocomplete="new-password"]').forEach((input,index)=>{let indicator=input.parentElement.querySelector('.password-strength');if(!indicator){indicator=document.createElement('span');indicator.className='password-strength';indicator.id='auth-password-strength-'+index;indicator.innerHTML='<span class="password-strength-track" aria-hidden="true"><span class="password-strength-bar"></span></span><span class="password-strength-label"></span>';input.after(indicator);input.setAttribute('aria-describedby',indicator.id);}const update=()=>{const [score,label]=strength(input.value);indicator.dataset.score=String(score);indicator.querySelector('.password-strength-label').textContent=label;};input.addEventListener('input',update);update();});}
document.addEventListener('submit',async event=>{
  const form=event.target,action=form.dataset.action;if(!action)return;event.preventDefault();if(!form.reportValidity())return;
  const button=form.querySelector('button');if(button)button.disabled=true;authNotice('Procesando…');
  try{
    const data=Object.fromEntries(new FormData(form));
    if(action==='register'){await authRequest('/auth/registro',data);form.reset();enhancePasswords();authNotice('Cuenta creada. Ya puedes volver al inicio e iniciar sesión.');return;}
    if(action==='mail'){await authRequest(data.purpose==='recuperar'?'/auth/solicitar-recuperacion':'/auth/solicitar-verificacion',{email:data.email});authNotice('Si el correo está registrado, recibirás un enlace.');return;}
    if(action==='challenge'){await authRequest('/auth/recuperar',{token:data.token,password_nueva:data.password_nueva});form.reset();enhancePasswords();authNotice('Contraseña actualizada. Ya puedes iniciar sesión.');return;}
    if(action==='verify'){await authRequest('/auth/verificar-email',{token:data.token});form.reset();authNotice('Correo verificado. Ya puedes iniciar sesión.');}
  }catch(error){authNotice(error.message,true);}finally{if(button)button.disabled=false;}
});
const linkToken=new URLSearchParams((location.search.slice(1)||'')+'&'+(location.hash.slice(1)||'')).get('token');
if(linkToken){const input=document.querySelector('input[name="token"]');if(input)input.value=linkToken;history.replaceState(null,'',location.pathname);}
enhancePasswords();
