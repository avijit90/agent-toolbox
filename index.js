// Directory-form entrypoint for OpenCode 2.x. A config entry such as
// `"plugin": ["/path/to/agent-toolbox"]` must name a directory with an index
// entrypoint; Git and npm installs resolve through package.json `main`.
export { default } from "./.opencode/plugins/agent-toolbox.js";
