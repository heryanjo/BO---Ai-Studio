import {readFileSync, writeFileSync, readdirSync, mkdirSync, copyFileSync} from "node:fs";
import {join} from "node:path";
const assets = {};
function add(folder, prefix) {
  for (const file of readdirSync(folder, {withFileTypes:true})) {
    const path = join(folder,file.name);
    if (file.isDirectory()) add(path,prefix+file.name+"/");
    else assets[prefix+file.name] = readFileSync(path).toString("base64");
  }
}
add("src/static","/static/studio/");
add("src/samples","/samples/");
const html = readFileSync("src/workspace.html","utf8");
mkdirSync("dist/server",{recursive:true});
mkdirSync("dist/.openai",{recursive:true});
copyFileSync(".openai/hosting.json","dist/.openai/hosting.json");
const modules = ["admin.js", "worker.js"].map(file => readFileSync(file, "utf8")).join("\n");
writeFileSync("dist/server/index.js","const assets="+JSON.stringify(assets)+";\nconst workspace="+JSON.stringify(html)+";\n"+modules);
