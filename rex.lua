-- Optional, for Rex users: a key that opens or tucks away the Visualogical window, a second key for the
-- film-safe showcase, and the action the window's Resume button uses to take Rex to the session it made.
--
-- In ~/.config/rex/init.lua (path to your checkout):
--   dofile(os.getenv("HOME") .. "/src/visualogical/rex.lua").setup{ timeline_key = "ctrl+a>y", showcase_key = "ctrl+a>shift+y" }
-- Options: timeline_key, showcase_key, command (the timeline script; default ~/.local/bin/visualogical).
local M = {}

local function run(argv)
  local r, err = rex.exec(argv, { timeout = 25 })
  if not r then error(tostring(err), 0) end
  if not r.ok then error((r.stderr or "failed"):sub(1, 200), 0) end
end

function M.setup(opts)
  opts = opts or {}
  local timeline = opts.command or (os.getenv("HOME") .. "/.local/bin/visualogical")
  local function action(name, title, fn, key)
    rex.action({ name = name, title = title, run = fn })
    if key then rex.bind(key, name) end
  end

  action("timeline_open", "Visualogical", function()
    run({ timeline, "app" })
    return { ok = true }
  end, opts.timeline_key)
  action("timeline_showcase", "Visualogical Showcase", function()
    run({ timeline, "showcase" })
    return { ok = true }
  end, opts.showcase_key)

  -- Resume (in the window) makes a session, then runs this to take the app to it.
  rex.action{
    name = "timeline_go", title = "Go to the Session Visualogical Opened", keywords = "timeline resume",
    run = function()
      local f = io.open(os.getenv("HOME") .. "/Library/Caches/work-timeline/go")
      if not f then error("timeline: nothing to go to", 0) end
      local sid = f:read("*l"); f:close()
      rex.client.queue("session.select", { session_id = sid })
      return { session_id = sid }
    end,
  }
end

return M
