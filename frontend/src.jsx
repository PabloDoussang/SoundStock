import React, {useEffect, useState} from 'react';
import {createRoot} from 'react-dom/client';
import './style.css';

const base = '/api/v0/';
const externalWarehouseUrl = import.meta.env.DEV ? 'http://127.0.0.1:8000/bodega-externa/' : '/bodega-externa/';
const categories = ['Cuerdas', 'Percusión', 'Teclados', 'Audio', 'DJ', 'Accesorios'];
const blank = {sku: '', nombre: '', precio: 0, stock: 0, categoria: '', ubicacion: 'Por asignar', minimo: 5};
let access = '';
let refresh = '';
let renewing;

class RequestError extends Error {
  constructor(status, body) {
    super(status === 403 ? (body?.detail || 'Tu cuenta no tiene permiso para esta operación.') :
      status === 404 ? 'El registro solicitado ya no está disponible.' :
      status === 400 ? (body?.detail || 'Revisa los campos indicados.') :
      status === 401 ? (body?.detail || 'No se pudo validar la sesión.') :
      'El servicio no está disponible en este momento.');
    this.status = status;
    this.body = body;
  }
}

async function request(path, {method = 'GET', data, token = ''} = {}) {
  let response;
  try {
    response = await fetch(base + path, {method, headers: {
      'Accept': 'application/json',
      ...(data === undefined ? {} : {'Content-Type': 'application/json'}),
      ...(token ? {'Authorization': 'Bearer ' + token} : {}),
    }, body: data === undefined ? undefined : JSON.stringify(data)});
  } catch {
    throw new Error('No se pudo conectar con Bodega. Revisa la conexión e inténtalo nuevamente.');
  }
  if (response.status === 204) return null;
  const body = await response.json().catch(() => null);
  if (!response.ok) throw new RequestError(response.status, body);
  if (body === null) throw new Error('El servidor no entregó una respuesta válida.');
  return body;
}

async function api(path, config = {}) {
  const usedToken = access;
  try {
    return await request(path, {...config, token: usedToken});
  } catch (error) {
    if (error.status !== 401 || (path.startsWith('integracion/') && !error.body?.code)) throw error;
    if (usedToken !== access && access) return request(path, {...config, token: access});
    if (!refresh) throw error;
    renewing ??= request('auth/refresh/', {method: 'POST', data: {refresh}})
      .then(tokens => { access = tokens.access; refresh = tokens.refresh || refresh; })
      .finally(() => { renewing = null; });
    await renewing;
    return request(path, {...config, token: access});
  }
}

function Field({name, label, value, change, error, type = 'text', required = true}) {
  return <label>{label}
    {name === 'categoria' ?
      <><input name={name} value={value} onChange={change} list="categorias" required/><datalist id="categorias">{categories.map(item => <option key={item}>{item}</option>)}</datalist></> :
      <input name={name} value={value} onChange={change} type={type} required={required}
        min={type === 'number' ? 0 : undefined} step={name === 'precio' ? 0.01 : type === 'number' ? 1 : undefined} aria-invalid={!!error}/>}
    {error && <span className="field-error">{error}</span>}
  </label>;
}

function Integration({canWrite, onError}) {
  const [items, setItems] = useState(null);
  const [critical, setCritical] = useState(null);
  const [draft, setDraft] = useState({solicitud: '', movimiento: ''});
  const [result, setResult] = useState('');
  const [busy, setBusy] = useState(false);
  async function run(action) {
    setBusy(true);
    setResult('');
    try { await action(); } catch (error) { onError(error, false); }
    finally { setBusy(false); }
  }
  function renderRows(rows, empty) {
    return rows.length ? <ul>{rows.map((row, index) => <li key={row.id ?? index}>
      <strong>{row.sku}</strong> · {row.cantidad !== undefined ? 'Solicitadas: ' + row.cantidad : 'Stock sucursal: ' + row.stock + ' · Mínimo: ' + row.minimo}
      {row.stock_bodega !== undefined && ' · Stock bodega: ' + row.stock_bodega}
      {row.referencia && ' · ' + row.referencia}
      {canWrite && row.stock_bodega !== undefined && row.cantidad !== undefined &&
        <button type="button" className="quiet" onClick={() => setDraft({...draft, solicitud: row.id})}>Usar solicitud #{row.id}</button>}
    </li>)}</ul> : <p>{empty}</p>;
  }
  return <section className="panel">
    <h2>Integración con Sucursal</h2>
    <div className="toolbar">
      <button disabled={busy} onClick={() => run(async () => setItems(await api('integracion/reposiciones/')))}>Consultar reposiciones</button>
      <button disabled={busy} onClick={() => run(async () => setCritical(await api('integracion/stock-critico/')))}>Consultar stock crítico</button>
    </div>
    {items && <><h3>Solicitudes de Sucursal con stock en Bodega</h3>{renderRows(items.solicitudes_sucursal, 'Sucursal no reporta solicitudes.')}
      <h3>Solicitudes recibidas por Bodega</h3>{renderRows(items.recibidas_en_bodega, 'Bodega aún no ha recibido solicitudes.')}</>}
    {critical && <><h3>Productos con stock crítico en Sucursal</h3>{renderRows(critical, 'Sucursal no reporta stock crítico.')}</>}
    {canWrite && <form onSubmit={event => {
      event.preventDefault();
      run(async () => {
        const notice = await api('integracion/despachos/', {method: 'POST', data: draft});
        setResult('Aviso #' + notice.id + ' registrado · ' + notice.referencia);
      });
    }}>
      <h3>Avisar un despacho de Bodega</h3>
      <p>Usa el ID de una salida registrada en Movimientos y el ID de la solicitud en Sucursal.</p>
      <div className="form-grid">
        <Field name="solicitud" label="ID de solicitud" value={draft.solicitud} type="number" change={event => setDraft({...draft, solicitud: event.target.value})}/>
        <Field name="movimiento" label="ID de salida" value={draft.movimiento} type="number" change={event => setDraft({...draft, movimiento: event.target.value})}/>
      </div>
      <button disabled={busy}>Enviar aviso</button>
      {result && <p role="status">{result}</p>}
    </form>}
  </section>;
}

function App() {
  const [user, setUser] = useState(null);
  const [products, setProducts] = useState([]);
  const [selection, setSelection] = useState(null);
  const [draft, setDraft] = useState(blank);
  const [fields, setFields] = useState({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [search, setSearch] = useState('');
  const [remove, setRemove] = useState(false);
  const [patch, setPatch] = useState(false);
  const [tab, setTab] = useState('inventory');
  const canWrite = user?.rol === 'Operador' || user?.rol === 'Administrador';

  function clearSession() {
    access = '';
    refresh = '';
    setUser(null);
    setProducts([]);
    setSelection(null);
    setDraft(blank);
    setRemove(false);
    setTab('inventory');
  }
  function showError(failure, clear = true) {
    if (failure.status === 401 && clear && user) {
      clearSession();
      setError('La sesión venció. Ingresa nuevamente.');
      return;
    }
    setError(failure.message);
    setFields(failure.status === 400 ? failure.body ?? {} : {});
  }
  async function run(action) {
    setError('');
    setFields({});
    setMessage('');
    setBusy(true);
    try { await action(); } catch (failure) { showError(failure); }
    finally { setBusy(false); }
  }
  async function load() { setProducts(await api('products/')); }
  function reset() {
    setSelection(null); setDraft(blank); setFields({}); setRemove(false); setPatch(false);
  }
  const filtered = products.filter(product => (product.sku + ' ' + product.nombre + ' ' + product.ubicacion)
    .toLocaleLowerCase('es').includes(search.trim().toLocaleLowerCase('es')));
  useEffect(() => { document.title = 'SoundStock · Inventario React'; }, []);

  return <>
    <header><a className="brand" href="/">SoundStock <span>Bodega Music Pro</span></a>
      {user && <div className="identity"><span>{user.username} · {user.rol}</span>
        <button className="quiet" disabled={busy} onClick={() => run(async () => {
          try { await request('auth/logout/', {method: 'POST', data: {refresh}}); }
          finally { clearSession(); }
        })}>Salir</button></div>}
    </header>
    <main>
      {error && <p role="alert" className="notice error">{error}</p>}
      {message && <p role="status" className="notice success">{message}</p>}
      {!user ? <section className="panel login"><h1>Ingresar a inventario</h1>
        <form onSubmit={event => {
          event.preventDefault();
          const data = Object.fromEntries(new FormData(event.currentTarget));
          run(async () => {
            const tokens = await request('auth/login/', {method: 'POST', data});
            access = tokens.access; refresh = tokens.refresh;
            const account = await api('auth/me/');
            if (account.rol === 'Sucursal API') {
              clearSession();
              throw new Error('Esta cuenta está destinada a la integración externa.');
            }
            await load();
            setUser(account);
          });
        }}>
          <label>Nombre de usuario<input name="username" autoComplete="username" required/></label>
          <label>Contraseña<input name="password" type="password" autoComplete="current-password" required/></label>
          <button disabled={busy}>{busy ? 'Ingresando…' : 'Ingresar'}</button>
        </form>
        <a href="/">Volver al panel de bodega</a>
      </section> : <>
        <div className="heading"><h1>{tab === 'inventory' ? 'Inventario de bodega' : 'Integraciones'}</h1><a href="/">Abrir panel de bodega</a></div>
        <nav className="toolbar" aria-label="Secciones">
          <button aria-pressed={tab === 'inventory'} onClick={() => {setError(''); setTab('inventory');}}>Inventario</button>
          {canWrite && <a href={externalWarehouseUrl}>Bodega externa</a>}
          <button aria-pressed={tab === 'integration'} onClick={() => {setError(''); setTab('integration');}}>Servicios de Sucursal</button>
        </nav>
        {tab === 'integration' ? <Integration canWrite={canWrite} onError={showError}/> : <div className="layout">
          <section className="panel inventory">
            <div className="toolbar"><label className="search">Buscar producto<input type="search" value={search} onChange={event => setSearch(event.target.value)} placeholder="SKU, nombre o ubicación"/></label>
              <button disabled={busy} className="quiet" onClick={() => run(load)}>Actualizar</button>
              {canWrite && <button disabled={busy} onClick={reset}>Nuevo producto</button>}</div>
            <p className="muted">{filtered.length} de {products.length} productos</p>
            <div className="table-scroll"><table><thead><tr><th>SKU</th><th>Producto</th><th>Precio CLP</th><th>Stock</th><th>Acción</th></tr></thead>
              <tbody>{filtered.map(row => <tr key={row.id}>
                <td>{row.sku}</td><td>{row.nombre}</td><td>{new Intl.NumberFormat('es-CL').format(row.precio)}</td>
                <td><span className={row.stock <= row.minimo ? 'low' : ''}>{row.stock}</span></td>
                <td><button className="quiet" disabled={busy} aria-label={'Ver ' + row.sku} onClick={() => run(async () => {
                  const product = await api('products/' + row.id + '/');
                  setSelection(product.id); setDraft(product); setRemove(false); setPatch(false);
                })}>Ver</button></td>
              </tr>)}</tbody></table></div>
          </section>
          {(selection || canWrite) && <section className="panel editor">
            <h2>{selection ? 'Detalle de producto' : 'Nuevo producto'}</h2>
            {selection && <p className="muted">Producto #{selection}</p>}
            <form onSubmit={event => {
              event.preventDefault();
              run(async () => {
                const endpoint = 'products/' + (selection ? selection + '/' : '');
                const result = await api(endpoint, {method: selection ? (patch ? 'PATCH' : 'PUT') : 'POST',
                  data: patch ? {stock: draft.stock} : Object.fromEntries(Object.keys(blank).filter(key => key !== 'categoria' || draft[key]).map(key => [key, draft[key]]))});
                setSelection(result.id); setDraft(result); setPatch(false); await load();
                setMessage('Producto guardado: ' + result.sku);
              });
            }}>
              {selection && canWrite && <label className="check"><input type="checkbox" checked={patch} onChange={event => setPatch(event.target.checked)}/> Solo actualizar stock</label>}
              <fieldset disabled={!canWrite || busy}>
                {[
                  ['sku', 'SKU'], ['nombre', 'Nombre'], ['precio', 'Precio CLP', 'number'], ['stock', 'Stock', 'number'],
                  ['categoria', 'Categoría'], ['ubicacion', 'Ubicación'], ['minimo', 'Stock mínimo', 'number'],
                ].filter(([name]) => !patch || name === 'stock').map(([name, label, type]) =>
                  <Field key={name} name={name} label={label} type={type} value={draft[name]}
                    error={fields[name]} change={event => setDraft({...draft, [name]: event.target.value})}/>)}
              </fieldset>
              {canWrite && <button disabled={busy}>{selection ? 'Guardar cambios' : 'Crear producto'}</button>}
            </form>
            {selection && user.rol === 'Administrador' && <div className="delete-box">
              {remove ? <><p>¿Confirmas retirar {draft.sku} del inventario?</p>
                <button className="danger" disabled={busy} onClick={() => run(async () => {
                  await api('products/' + selection + '/', {method: 'DELETE'});
                  reset(); await load(); setMessage('Producto retirado del inventario.');
                })}>Confirmar eliminación</button> <button className="quiet" onClick={() => setRemove(false)}>Cancelar</button></>
              : <button className="quiet" disabled={busy} onClick={() => setRemove(true)}>Eliminar producto</button>}
            </div>}
          </section>}
        </div>}
      </>}
    </main>
  </>;
}

createRoot(document.getElementById('root')).render(<App/>);
