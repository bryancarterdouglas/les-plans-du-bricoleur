/* Les plans du bricoleur : transforme un fichier DWG en DXF, dans un processus à part.
   Utilise LibreDWG (licence GPL 3) : voir SOURCE.txt et LICENCE-GPL-3.0.txt.
   Si ce dossier change, changer aussi le nom DWG dans sw.js. */
import createModule from './libredwg-web.js';

self.onmessage = async function (ev) {
  try {
    const m = await createModule({ wasmBinary: ev.data.wasm, print: function () {}, printErr: function () {} });
    m.FS.writeFile('a.dwg', new Uint8Array(ev.data.dwg));
    /* en dessous de 128, LibreDWG signale des détails ignorés : le dessin reste utilisable */
    const code = m.dwg_write_dxf('a.dwg', 'a.dxf');
    if (code >= 128) throw new Error('DWG illisible (' + code + ')');
    const dxf = m.FS.readFile('a.dxf').slice().buffer;
    self.postMessage({ ok: true, dxf: dxf }, [dxf]);
  } catch (e) {
    self.postMessage({ ok: false });
  }
};
