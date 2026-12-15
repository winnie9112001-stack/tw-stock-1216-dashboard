const fs = require('fs');

const html = fs.readFileSync('c:/Users/winni/OneDrive/桌面/股票/index.html', 'utf8');

const scriptMatches = [...html.matchAll(/<script[\s\S]*?<\/script>/gi)];
const mainScript = scriptMatches[4][0].replace(/^<script>/i, '').replace(/<\/script>$/i, '');

// 載入真實市場資料庫
const realData = JSON.parse(fs.readFileSync('c:/Users/winni/OneDrive/桌面/股票/data/realtime_stock_history.json', 'utf8'));

const elements = {};
function getOrCreateEl(id) {
  if (!elements[id]) {
    elements[id] = {
      id: id,
      innerText: '',
      innerHTML: '',
      textContent: '',
      className: '',
      style: {},
      classList: {
        add: function(c) { this[c] = true; },
        remove: function(c) { delete this[c]; },
        contains: function(c) { return Boolean(this[c]); }
      },
      getContext: () => ({
        fillRect: () => {},
        clearRect: () => {},
        createLinearGradient: () => ({ addColorStop: () => {} })
      }),
      value: '',
      appendChild: () => {}
    };
  }
  return elements[id];
}

const document = {
  addEventListener: () => {},
  createElement: () => ({ setAttribute: ()=>{}, value: '', textContent: '', selected: false }),
  getElementById: (id) => getOrCreateEl(id)
};

const window = {
  addEventListener: () => {}
};
const Chart = function() {
  return { destroy: () => {}, update: () => {}, resize: () => {} };
};
Chart.register = () => {};
const lucide = { createIcons: () => {} };
const fetch = () => Promise.resolve({
  ok: true,
  json: () => Promise.resolve(realData)
});

eval(mainScript);

// 模擬真實環境初始化
initPage();
console.log('✅ initPage SUCCESS with real-time architecture!');

// 測試即時切換股票
changeCompany('1216');
console.log('1216 統一 走勢圖名稱:', elements['chart-stock-name'].innerText);
console.log('1216 統一 現價:', elements['chart-stock-price'].innerText);
console.log('1216 統一 漲跌:', elements['chart-stock-change'].innerText);

changeCompany('1210');
console.log('1210 大成 走勢圖名稱:', elements['chart-stock-name'].innerText);
console.log('1210 大成 現價:', elements['chart-stock-price'].innerText);
console.log('1210 大成 漲跌:', elements['chart-stock-change'].innerText);

changeCompany('1264');
console.log('1264 德麥 走勢圖名稱:', elements['chart-stock-name'].innerText);
console.log('1264 德麥 現價:', elements['chart-stock-price'].innerText);
console.log('1264 德麥 漲跌:', elements['chart-stock-change'].innerText);
