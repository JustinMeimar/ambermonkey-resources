// Browsertime post-script: gathers the startup profile from every live process
// before the browser shuts down. Live gathering moves child profiles through
// shared memory; shutdown profiles travel as single IPC messages, and a child
// whose profile exceeds the IPC message limit is silently left out.
module.exports = async function (context, commands) {
  await commands.js.runPrivileged('Services.profiler.Pause();');
  const error = await commands.js.runPrivilegedAsync(`
    const callback = arguments[arguments.length - 1];
    Services.profiler
      .dumpProfileToFileAsync(Services.env.get("ION_WARMUP_PROFILE"))
      .then(() => callback(null), e => callback(String(e)));
  `);
  if (error) {
    throw new Error(`Gathering the profile failed: ${error}`);
  }
};
