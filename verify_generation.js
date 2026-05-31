const fs = require('fs');

const html = fs.readFileSync('ontology-agent-product/index.html', 'utf8');
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map((match) => match[1]);

if (!scripts.length) {
  throw new Error('no script found');
}

for (const script of scripts) {
  new Function(script);
}

const script = scripts.join('\n');
const buildStart = script.indexOf('function buildMarkdown');
const setStart = script.indexOf('    function setDocument');

if (buildStart < 0 || setStart < 0) {
  throw new Error('buildMarkdown boundaries not found');
}

const fnSource = script.slice(buildStart, setStart);
const factory = new Function(`${fnSource}; return buildMarkdown;`);
const buildMarkdown = factory();

global.activeScenario = { title: '售前资料生成工作台' };

const input = {
  customerName: '测试客户',
  projectName: '本体驱动售前项目',
  brief: '测试材料：客户需要从知识库升级为业务语义引擎。'
};

const expected = ['research', 'prep', 'matrix', 'ppt', 'request', 'ontology', 'pain', 'solution', 'workflow', 'quality', 'value'];
const generationLengths = Object.fromEntries(
  expected.map((type) => [type, buildMarkdown.call(global, type, input, '测试生成').length])
);
const failed = Object.entries(generationLengths).filter(([, length]) => length < 120);

console.log(JSON.stringify({
  syntax: 'PASS',
  generationLengths,
  status: failed.length ? 'FAIL' : 'PASS'
}, null, 2));

if (failed.length) {
  process.exit(1);
}
