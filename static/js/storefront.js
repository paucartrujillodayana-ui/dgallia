/* ===== Carrito interactivo D'Gallia ===== */
let carrito = [];

const $contador   = document.getElementById('contador-carrito');
const $lista      = document.getElementById('lista-carrito');
const $vacio      = document.getElementById('carrito-vacio');
const $resumen    = document.getElementById('resumen-carrito');
const $total      = document.getElementById('total-carrito');

function formatear(n){ return n.toFixed(2); }

function renderizar(){
  const cantidadTotal = carrito.reduce((s,i)=> s + i.cantidad, 0);
  $contador.textContent = cantidadTotal;

  if(carrito.length === 0){
    $vacio.classList.remove('d-none');
    $resumen.classList.add('d-none');
    // limpia tarjetas previas
    $lista.querySelectorAll('.item-carrito').forEach(e=>e.remove());
    return;
  }

  $vacio.classList.add('d-none');
  $resumen.classList.remove('d-none');
  $lista.querySelectorAll('.item-carrito').forEach(e=>e.remove());

  let total = 0;
  carrito.forEach((item, idx)=>{
    total += item.precio * item.cantidad;
    const div = document.createElement('div');
    div.className = 'item-carrito d-flex justify-content-between align-items-center py-2 border-bottom';
    div.innerHTML = `
      <div class="me-2">
        <div class="fw-600" style="font-size:.92rem">${item.nombre}</div>
        <small class="text-muted">S/ ${formatear(item.precio)} c/u</small>
      </div>
      <div class="d-flex align-items-center gap-1">
        <button class="btn btn-sm btn-light menos" data-idx="${idx}">−</button>
        <span class="px-1">${item.cantidad}</span>
        <button class="btn btn-sm btn-light mas" data-idx="${idx}">+</button>
        <button class="btn btn-sm btn-icono btn-eliminar quitar" data-idx="${idx}"><i class="bi bi-trash"></i></button>
      </div>`;
    $lista.appendChild(div);
  });
  $total.textContent = formatear(total);
}

// Agregar al carrito
document.querySelectorAll('.agregar').forEach(btn=>{
  btn.addEventListener('click', ()=>{
    const id = parseInt(btn.dataset.id);
    const existente = carrito.find(i=> i.id === id);
    if(existente){ existente.cantidad++; }
    else{
      carrito.push({ id, nombre: btn.dataset.nombre, precio: parseFloat(btn.dataset.precio), cantidad: 1 });
    }
    renderizar();
    // pequeña animación del botón
    btn.innerHTML = '<i class="bi bi-check-lg"></i>';
    setTimeout(()=> btn.innerHTML = '<i class="bi bi-bag-plus"></i>', 800);
  });
});

// +, −, quitar (delegación de eventos)
$lista.addEventListener('click', (e)=>{
  const mas    = e.target.closest('.mas');
  const menos  = e.target.closest('.menos');
  const quitar = e.target.closest('.quitar');
  if(mas){ carrito[mas.dataset.idx].cantidad++; renderizar(); }
  if(menos){
    const i = menos.dataset.idx;
    carrito[i].cantidad--;
    if(carrito[i].cantidad <= 0) carrito.splice(i,1);
    renderizar();
  }
  if(quitar){ carrito.splice(quitar.dataset.idx,1); renderizar(); }
});

// Confirmar pedido -> guarda en la base de datos
document.getElementById('btn-pedir').addEventListener('click', async ()=>{
  const nombre = document.getElementById('cli-nombre').value.trim();
  if(!nombre){ alert('Por favor escribe tu nombre.'); return; }

  const datos = {
    nombre,
    email: document.getElementById('cli-email').value.trim(),
    telefono: document.getElementById('cli-telefono').value.trim(),
    items: carrito.map(i=> ({ id: i.id, cantidad: i.cantidad }))
  };

  try{
    const resp = await fetch('/pedido', {
      method:'POST',
      headers:{ 'Content-Type':'application/json' },
      body: JSON.stringify(datos)
    });
    const r = await resp.json();
    if(r.ok){
      alert(`¡Gracias ${nombre}! Tu pedido por S/ ${formatear(r.total)} fue registrado. Te contactaremos pronto. 🎂`);
      carrito = [];
      document.getElementById('cli-nombre').value = '';
      document.getElementById('cli-email').value = '';
      document.getElementById('cli-telefono').value = '';
      renderizar();
      bootstrap.Offcanvas.getInstance(document.getElementById('carrito')).hide();
    }else{
      alert(r.msg || 'No se pudo registrar el pedido.');
    }
  }catch(err){
    alert('Ocurrió un error al enviar el pedido. Intenta de nuevo.');
  }
});

renderizar();
