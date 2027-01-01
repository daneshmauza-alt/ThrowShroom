-- Pure schema and atomic session transitions. Never mutate the supplied record.
local Data = {}
-- selene: allow(incorrect_standard_library_use)
local Animals = if script then require(game:GetService("ReplicatedStorage").AnimalConfig) else require("./AnimalConfig")
Data.MaxCount = 9007199254740990

local function defaultCollection()
	local collection = {}
	for _, species in Animals.Species do
		collection[species.SaveKey] = 0
	end
	return collection
end

function Data.saveKey(speciesName)
	return Animals.SaveKey(speciesName)
end

function Data.integer(value)
	return type(value) == "number" and value == value and value >= 0 and value <= Data.MaxCount and value % 1 == 0
end

function Data.copy(value)
	if type(value) ~= "table" then
		return value
	end
	local out = {}
	for key, child in value do
		out[key] = Data.copy(child)
	end
	return out
end

function Data.read(raw)
	if raw == nil then
		return {
			SchemaVersion = 1,
			Collection = defaultCollection(),
			Statistics = { TotalSuccessfulThrows = 0 },
			LastSavedAt = 0,
		}
	end
	if type(raw) ~= "table" then
		return nil, "InvalidRecord"
	end
	local out = Data.copy(raw)
	if out.SchemaVersion == nil then
		-- Day 2 had no store. Only this explicit legacy shape is migrated.
		if not Data.integer(out.KelinciBriar) then
			return nil, "UnknownLegacySchema"
		end
		out.SchemaVersion = 1
		out.Collection = { BriarRabbit = out.KelinciBriar }
		out.Statistics = { TotalSuccessfulThrows = out.KelinciBriar }
		out.LastSavedAt = 0
		out.KelinciBriar = nil
	end
	if out.SchemaVersion ~= 1 then
		return nil, "UnsupportedSchema"
	end
	if
		type(out.Collection) ~= "table"
		or type(out.Statistics) ~= "table"
		or not Data.integer(out.Statistics.TotalSuccessfulThrows)
		or not Data.integer(out.LastSavedAt)
	then
		return nil, "InvalidSchema"
	end
	for name, count in out.Collection do
		if type(name) ~= "string" or not Data.integer(count) then
			return nil, "InvalidCollection"
		end
	end
	for _, species in Animals.Species do
		local key = species.SaveKey
		if out.Collection[key] == nil then
			out.Collection[key] = 0
		elseif not Data.integer(out.Collection[key]) then
			return nil, "InvalidCollection"
		end
	end
	local lock = out.Session
	if
		lock ~= nil
		and (
			type(lock) ~= "table"
			or type(lock.Owner) ~= "string"
			or lock.Owner == ""
			or not Data.integer(lock.ExpiresAt)
		)
	then
		return nil, "InvalidSession"
	end
	return out
end

function Data.claim(raw, owner, now, lease)
	local out, err = Data.read(raw)
	if not out then
		return nil, err
	end
	if out.Session and out.Session.Owner ~= owner and out.Session.ExpiresAt > now then
		return nil, "SessionConflict"
	end
	out.Session = { Owner = owner, ExpiresAt = now + lease }
	return out
end

function Data.save(raw, snapshot, owner, now, lease, release, operationId)
	local out, err = Data.read(raw)
	if not out then
		return nil, err
	end
	-- A response may fail after a successful release. Retrying that exact operation is safe.
	if release and out.Session == nil and out.LastOperation == operationId then
		return out
	end
	if not out.Session or out.Session.Owner ~= owner or out.Session.ExpiresAt <= now then
		return nil, "SessionLost"
	end
	local valid, invalid = Data.read(snapshot)
	if not valid then
		return nil, invalid
	end
	for name, count in valid.Collection do
		out.Collection[name] = count
	end
	out.Statistics = valid.Statistics
	out.LastSavedAt = now
	out.LastOperation = operationId
	out.Session = if release then nil else { Owner = owner, ExpiresAt = now + lease }
	return out
end

return Data
