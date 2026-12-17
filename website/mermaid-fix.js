// d3가 sideEffects: false라서 번들에서 d3-transition이 빠지고,
// mermaid 노드에 마우스를 올릴 때 "tooltipElem.transition is not a function"이 난다.
import 'd3-transition';
