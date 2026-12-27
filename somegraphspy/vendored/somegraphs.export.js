/*!
somegraphsts

# The MIT License (MIT)

Copyright © 2026 Weizmann Institute of Science

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
documentation files (the "Software"), to deal in the Software without restriction, including without limitation the
rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit
persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the
Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE
WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

--------------------------------------------------------------------------------

somegraphsts holds these packages, each under its own license.
*/
"use strict";(()=>{var h=new Set(["PngFormat","SvgFormat","PdfFormat"]);function d(e){try{return s(e).validate(),Promise.resolve({})}catch(r){return Promise.resolve(n(r))}}async function u(e,r){try{let o=s(e);await p(SomeGraphs.used_fonts(o));let a=await o.compile({size:r});return{figure:a.to_json(),sizes:SomeGraphs.page_message(SomeGraphs.to_wire(a.sizes,{name:"sizes"}))}}catch(o){return n(o)}}async function f(e,r,o){try{m(r);let a=s(e);await p(SomeGraphs.used_fonts(a));let t=await a.render({format:r,size:o});return{format:r,content:l(t.content),sizes:SomeGraphs.page_message(SomeGraphs.to_wire(G(t),{name:"sizes"}))}}catch(a){return n(a)}}async function y(e,r,o){try{m(r);let a=SomeGraphs.page_message_wire(JSON.parse(o),{name:"sizes"}),t=SomeGraphs.from_wire("GraphSizes",a.json,a.buffers,{name:"sizes"}),i=JSON.parse(e),g=new SomeGraphs.GraphFigure({figure:i,sizes:t,graph_kind:SomeGraphs.figure_graph_kind(i.layout)});await p(SomeGraphs.figure_fonts(i.layout));let c=await g.render({format:r});return{format:r,content:l(c.content)}}catch(a){return n(a)}}async function S(e){try{let r=s(e);if(!(r instanceof SomeGraphs.HeatmapGraph))throw new Error(`can't place a ${r.kind}, only a HeatmapGraph`);let o=await SomeGraphs.place_heatmap(r);return{placement:SomeGraphs.page_message(SomeGraphs.to_wire(o,{name:"placement"}))}}catch(r){return n(r)}}function s(e){let r=SomeGraphs.page_message_wire(e,{name:"graph"});return SomeGraphs.from_wire("Graph",r.json,r.buffers,{name:"graph"})}async function p(e){await SomeGraphs.load_fonts(e,void 0,!0)}function m(e){if(!h.has(e))throw new Error(`not a format of a static drawing: ${e}`)}function l(e){return typeof e=="string"?e:SomeGraphs.base64(e)}function G(e){if(e.sizes===null)throw new Error(`a drawing of ${e.format} has no sizes`);return e.sizes}function n(e){return e instanceof SomeGraphs.InvalidGraphError?{error:{kind:"invalid_graph",message:e.message}}:e instanceof SomeGraphs.FontLoadError?{error:{kind:"font_load",message:e.message}}:{error:{kind:"internal",message:e instanceof Error?e.stack??e.message:String(e)}}}globalThis.SomeGraphsExport={validate:d,compile:u,render_graph:f,render_figure:y,place_heatmap:S};})();
