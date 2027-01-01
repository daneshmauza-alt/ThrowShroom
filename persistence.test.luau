local Data = require("./ProfileData")
local ProfileStore = require("./ProfileStore")
local Config = require("./DataConfig")
local Animals = require("./AnimalConfig")
local tests = 0
local function test(name, run)
	run()
	tests += 1
	print("PASS: " .. name)
end
local function fixture()
	local time = 1000
	local mock = { records = {}, calls = 0, fail = 0, afterCommit = 0, hook = nil }
	function mock:UpdateAsync(key, transform)
		self.calls += 1
		if self.fail > 0 then
			self.fail -= 1
			error("throttled")
		end
		if self.hook then
			local hook = self.hook
			self.hook = nil
			hook()
		end
		local source = Data.copy(self.records[key])
		local first = transform(Data.copy(source))
		local out = transform(source) -- Roblox may invoke a callback repeatedly.
		assert((first == nil) == (out == nil))
		if out then
			self.records[key] = Data.copy(out)
		end
		if self.afterCommit > 0 then
			self.afterCommit -= 1
			error("response lost after commit")
		end
		return Data.copy(out)
	end
	local runtime = {
		now = function()
			return time
		end,
		clock = function()
			return time
		end,
		wait = function(seconds)
			time += seconds
		end,
		jitter = function()
			return 0
		end,
		warn = function() end,
	}
	local store = ProfileStore.new(mock, Config, runtime)
	local function load(id, owner)
		local profile = store:Open(id, owner)
		assert(store:Load(profile, time + 20))
		return profile
	end
	return store, mock, load, function()
		return time + 20
	end, function(seconds)
		time += seconds
	end
end

test("new player starts at zero, returning player keeps progress", function()
	local store, mock, load, deadline = fixture()
	local a = load(1, "A")
	assert(a.data.Collection.BriarRabbit == 0)
	assert(store:Collect(a, {}))
	assert(store:Save(a, true, deadline()))
	local b = load(1, "B")
	assert(b.data.Collection.BriarRabbit == 1 and b.data.Statistics.TotalSuccessfulThrows == 1)
	assert(mock.records.Player_1.Session.Owner == "B")
end)
test("two players, different targets, exactly one each", function()
	local store, _, load = fixture()
	local a, b = load(1, "A"), load(2, "B")
	assert(store:Collect(a, {}) and store:Collect(b, {}))
	assert(a.data.Collection.BriarRabbit == 1 and b.data.Collection.BriarRabbit == 1)
end)
test("shared target race and duplicate reward requests", function()
	local store, _, load = fixture()
	local a, b, target = load(1, "A"), load(2, "B"), {}
	assert(store:Collect(a, target))
	assert(not store:Collect(b, target) and not store:Collect(a, target))
	assert(a.data.Collection.BriarRabbit == 1 and b.data.Collection.BriarRabbit == 0)
end)
test("failed load never writes defaults or grants", function()
	local store, mock, _, deadline = fixture()
	mock.records.Player_1 = { KelinciBriar = 19 }
	mock.fail = 4
	local a = store:Open(1, "A")
	assert(not store:Load(a, deadline()))
	local calls = mock.calls
	assert(not store:Save(a, true, deadline()) and not store:Collect(a, {}))
	assert(mock.calls == calls and mock.records.Player_1.KelinciBriar == 19)
end)
test("save failure retains data, blocks rewards, later recovers", function()
	local store, mock, load, deadline = fixture()
	local a = load(1, "A")
	store:Collect(a, {})
	mock.fail = 4
	assert(not store:Save(a, false, deadline()))
	assert(a.data.Collection.BriarRabbit == 1 and not store:Collect(a, {}))
	assert(store:Save(a, false, deadline()))
	assert(mock.records.Player_1.Collection.BriarRabbit == 1)
end)
test("rapid rejoin conflicts, expired lease takeover rejects stale server", function()
	local store, mock, load, deadline, advance = fixture()
	local a = load(1, "A")
	store:Collect(a, {})
	local b = store:Open(1, "B")
	assert(not store:Load(b, deadline()) and b.error == "SessionConflict")
	advance(Config.LeaseSeconds + 1)
	assert(store:Load(b, deadline()))
	assert(not store:Save(a, false, deadline()) and a.state == "SessionLost")
	assert(mock.records.Player_1.Collection.BriarRabbit == 0)
end)
test("known legacy migration and future animal preservation", function()
	local store, mock, load, deadline = fixture()
	mock.records.Player_1 = { KelinciBriar = 12 }
	local a = load(1, "A")
	assert(a.data.Collection.BriarRabbit == 12)
	assert(a.data.Collection.Rabbit == nil and a.data.Collection.Squirrel == 0)
	a.data.Collection.FutureAnimal = 7
	assert(store:Save(a, true, deadline()))
	assert(mock.records.Player_1.Collection.FutureAnimal == 7)
end)
test("corrupt and future schemas fail closed unchanged", function()
	for _, bad in { -1, 0 / 0, math.huge, 0.5, "7" } do
		local value = Data.read(nil)
		value.Collection.BriarRabbit = bad
		assert(Data.read(value) == nil)
	end
	assert(Data.read({ SchemaVersion = 2 }) == nil)
	assert(Data.read({}) == nil and Data.read(false) == nil)
end)
test("transient retries back off and are bounded", function()
	local store, mock, load = fixture()
	mock.fail = 2
	local a = load(1, "A")
	assert(a.data and mock.calls == 3)
end)
test("overlapping saves and shutdown serialize through busy flag", function()
	local store, mock, load, deadline = fixture()
	local a = load(1, "A")
	store:Collect(a, {})
	mock.hook = function()
		local ok, err = store:Save(a, true, deadline())
		assert(not ok and err == "Busy")
		a.closing = true
		assert(not store:Collect(a, {}))
	end
	assert(store:Save(a, false, deadline()))
	assert(store:Save(a, true, deadline()))
	assert(mock.records.Player_1.Session == nil and mock.records.Player_1.Collection.BriarRabbit == 1)
end)
test("reward during autosave stays dirty, disconnect flushes latest revision", function()
	local store, mock, load, deadline = fixture()
	local a = load(1, "A")
	store:Collect(a, {})
	mock.hook = function()
		assert(store:Collect(a, {}))
	end
	assert(store:Save(a, false, deadline()) and a.state == "Pending")
	assert(mock.records.Player_1.Collection.BriarRabbit == 1)
	assert(store:Save(a, true, deadline()))
	assert(mock.records.Player_1.Collection.BriarRabbit == 2)
end)
test("ambiguous release retries never double increment", function()
	local store, mock, load, deadline = fixture()
	local a = load(1, "A")
	store:Collect(a, {})
	mock.afterCommit = 1
	assert(store:Save(a, true, deadline()))
	assert(mock.records.Player_1.Collection.BriarRabbit == 1 and mock.records.Player_1.Session == nil)
end)
test("lease expiry blocks rewards even before autosave", function()
	local store, _, load, _, advance = fixture()
	local a = load(1, "A")
	advance(Config.LeaseSeconds)
	assert(not store:Collect(a, {}))
end)
test("exhausted ambiguous release recovers with same operation token", function()
	local store, mock, load, deadline = fixture()
	local a = load(1, "A")
	store:Collect(a, {})
	mock.afterCommit = 4
	assert(not store:Save(a, true, deadline()))
	assert(store:Save(a, true, deadline()))
	assert(mock.records.Player_1.Collection.BriarRabbit == 1)
end)
test("save recovery does not reopen rewards before confirmed save", function()
	local store, mock, load, deadline = fixture()
	local a = load(1, "A")
	mock.fail = 4
	assert(not store:Save(a, false, deadline()))
	mock.hook = function()
		assert(not store:Collect(a, {}))
	end
	assert(store:Save(a, false, deadline()))
	assert(store:Collect(a, {}))
end)
test("all 30 species validate with Rabbit compatibility and canonical counters", function()
	local store, mock, load, deadline = fixture()
	local a = load(1, "A")
	for _, species in Animals.Species do
		assert(a.data.Collection[species.SaveKey] == 0, "Missing default " .. species.Name)
	end
	local squirrel, stag, unknown = { species = "Squirrel" }, { species = "GoldenStag" }, { species = "Unknown" }
	assert(store:Collect(a, squirrel) and store:Collect(a, stag), "Canonical species grants must work")
	assert(not store:Collect(a, unknown) and not unknown.claimed, "Unknown species must fail without a claim")
	assert(a.data.Collection.Squirrel == 1 and a.data.Collection.GoldenStag == 1)
	assert(a.data.Collection.BriarRabbit == 0 and a.data.Collection.Rabbit == nil)
	assert(a.data.Statistics.TotalSuccessfulThrows == 2)
	assert(store:Save(a, true, deadline()))
	local saved = mock.records.Player_1.Collection
	assert(saved.Squirrel == 1 and saved.GoldenStag == 1 and saved.BriarRabbit == 0)
end)
test("every canonical counter rejects corrupt values", function()
	for _, species in Animals.Species do
		local value = Data.read(nil)
		value.Collection[species.SaveKey] = -1
		assert(Data.read(value) == nil, "Corrupt counter accepted for " .. species.Name)
	end
end)

test("join retries a live lease until the previous server releases", function()
	local store, _, load, deadline = fixture()
	local old = load(1, "old")
	store:Collect(old, {})
	local joining = store:Open(1, "new")
	local retries = 0
	assert(store:LoadOnJoin(joining, function()
		retries += 1
		assert(joining.state == "Retrying" and not store:CanCollect(joining))
		assert(store:Save(old, true, deadline()))
	end))
	assert(retries == 1 and store:CanCollect(joining) and joining.data.Collection.BriarRabbit == 1)
end)

test("join stops on invalid schema, cancellation, and retry deadline", function()
	local store, mock, load = fixture()
	mock.records.Player_1 = { SchemaVersion = 999 }
	local invalid = store:Open(1, "new")
	assert(not store:LoadOnJoin(invalid, function() error("Retried corrupt data") end))
	assert(invalid.error == "UnsupportedSchema" and mock.calls == 1)
	load(2, "old")
	local leaving = store:Open(2, "leaving")
	assert(not store:LoadOnJoin(leaving, function() leaving.closing = true end))
	assert(not leaving.data)
	local waiting = store:Open(2, "waiting")
	local start = store.runtime.clock()
	assert(not store:LoadOnJoin(waiting, function()
		mock.records.Player_2.Session.ExpiresAt = store.runtime.now() + Config.LeaseSeconds
	end))
	assert(waiting.state == "LoadError" and not waiting.data)
	assert(store.runtime.clock() - start <= Config.LeaseSeconds + Config.LoadRetrySeconds)
end)
print("Persistence tests passed: " .. tests)
