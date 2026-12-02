'use strict';

const assert = require('assert');
global.window = {};
require('../tools/workbench.js');
const Workbench = window.Workbench;

function run(src) {
  const lines = [];
  const host = {
    api: {
      pinMode() {},
      digitalWrite() {},
      digitalRead() { return 0; },
      analogWrite() {},
      analogRead() { return 0; },
      Serial: {
        begin() {},
        print(v) { lines.push(String(v)); },
        println(v) { lines.push(String(v)); }
      }
    },
    millis() { return 0; },
    delay() {}
  };
  const vm = Workbench.compile(src, host, { maxSteps: 10000 });
  vm.runSetup();
  vm.runLoopOnce();
  return lines;
}

assert.deepStrictEqual(
  run('int a=10; int b=2; int c=a/b; void setup(){ Serial.println(c); } void loop(){}'),
  ['5'],
  '全局作用域除法不应触发 TDZ'
);

assert.deepStrictEqual(
  run('void setup(){ Serial.println("a\\nb\\t\\\\c"); } void loop(){}'),
  ['a\nb\t\\c'],
  '字符串转义应还原为真实控制字符'
);

assert.throws(
  () => run('void setup(){ Serial.println(missing); } void loop(){}'),
  /未定义的变量 missing/,
  '未定义变量必须显式报错，不能静默当作 0'
);

assert.throws(
  () => run('void setup(){ tone(5, 440); } void loop(){}'),
  /当前工作台未实现 tone/,
  '未实现 API 必须显式报错，不能静默返回 0'
);

console.log('workbench interpreter: 4 tests passed');
