-- DataStore-independent coordinator; the same code runs against the mock store tests.
-- selene: allow(incorrect_standard_library_use)
local Data = if script then require(script.Parent.ProfileData) else require("./ProfileData")
local Store = {}
Store.__index = Store

function Store.new(backend, config, runtime)
	return setmetatable({ backend = backend, config = config, runtime = runtime, serial = 0 }, Store)
end

function Store:_update(profile, transform, deadline)
	local lastError = "Unavailable"
	for attempt = 1, self.config.Attempts do
		if self.runtime.clock() >= deadline then
			return nil, "Deadline"
		end
		local rejected
		local ok, result = pcall(function()
			if self.runtime.budget and not self.runtime.budget() then
				error("RequestBudget")
			end
			return self.backend:UpdateAsync(profile.key, function(raw, info)
				local out, err = transform(raw)
				rejected = err
				if not out then
					return nil
				end
				local ids = if info then info:GetUserIds() else {}
				if not table.find(ids, profile.userId) then
					table.insert(ids, profile.userId)
				end
				return out, ids, if info then info:GetMetadata() else {}
			end)
		end)
		if ok and result then
			return result
		end
		if ok then
			return nil, rejected or "Cancelled"
		end
		lastError = tostring(result)
		self.runtime.warn("[CollectionData] " .. profile.key .. ": " .. lastError)
		if attempt < self.config.Attempts then
			local backoff = self.config.RetrySeconds * 2 ^ (attempt - 1) + self.runtime.jitter()
			if self.runtime.clock() + backoff >= deadline then
				break
			end
			self.runtime.wait(backoff)
		end
	end
	return nil, lastError
end

function Store:Open(userId, owner)
	local profile = {
		key = "Player_" .. userId,
		userId = userId,
		owner = owner,
		state = "Loading",
		revision = 0,
		savedRevision = 0,
		busy = false,
		closing = false,
	}
	return profile
end

function Store:Load(profile, deadline)
	if profile.busy or profile.data then
		return false, "Busy"
	end
	profile.busy = true
	local record, err = self:_update(profile, function(raw)
		return Data.claim(raw, profile.owner, self.runtime.now(), self.config.LeaseSeconds)
	end, deadline)
	profile.busy = false
	if not record then
		profile.state, profile.error = "LoadError", err
		return false, err
	end
	profile.data = record
	profile.expires = record.Session.ExpiresAt
	profile.state, profile.error = "Saved", nil
	return true
end

-- Bad saved data will not fix itself, so these are not retried.
local PERMANENT_LOAD_ERRORS = {
	InvalidRecord = true,
	UnknownLegacySchema = true,
	UnsupportedSchema = true,
	InvalidSchema = true,
	InvalidCollection = true,
	InvalidSession = true,
}
function Store:LoadOnJoin(profile, publishRetry)
	local runtime, config = self.runtime, self.config
	local deadline = runtime.clock() + config.LeaseSeconds + config.LoadRetrySeconds
	while not profile.closing and runtime.clock() < deadline do
		local ok, err = self:Load(profile, math.min(deadline, runtime.clock() + config.OperationSeconds))
		if ok or PERMANENT_LOAD_ERRORS[err] or profile.closing then
			return ok, err
		end
		if runtime.clock() + config.LoadRetrySeconds >= deadline then
			return false, err
		end
		profile.state = "Retrying"
		publishRetry()
		runtime.wait(config.LoadRetrySeconds)
	end
	profile.state = "LoadError"
	return false, profile.error or "Cancelled"
end

function Store:CanCollect(profile)
	return profile ~= nil
		and profile.data ~= nil
		and not profile.closing
		and not profile.suspended
		and (profile.state == "Saved" or profile.state == "Pending" or profile.state == "Saving")
		and profile.expires > self.runtime.now()
end

function Store:Collect(profile, target)
	if not self:CanCollect(profile) or type(target) ~= "table" or target.claimed then
		return false
	end
	local key = Data.saveKey(target.species or "Rabbit")
	if not key then
		return false
	end
	local data = profile.data
	if data.Collection[key] >= Data.MaxCount or data.Statistics.TotalSuccessfulThrows >= Data.MaxCount then
		return false
	end
	-- No yield: eligibility, target claim and both counters commit as one server action.
	target.claimed = true
	data.Collection[key] += 1
	data.Statistics.TotalSuccessfulThrows += 1
	profile.revision += 1
	if profile.state ~= "Saving" then
		profile.state = "Pending"
	end
	return true
end

function Store:Save(profile, release, deadline)
	if profile.busy then
		return false, "Busy"
	end
	if not profile.data then
		return false, "NotLoaded"
	end
	if profile.state == "Closed" then
		return true
	end
	if profile.state == "SessionLost" then
		return false, "SessionLost"
	end
	profile.busy = true
	if release then
		profile.closing = true
	end
	profile.state = "Saving"
	local snapshot, revision = Data.copy(profile.data), profile.revision
	self.serial += 1
	local operationId = profile.releaseOperation or (profile.owner .. ":" .. self.serial)
	if release then
		profile.releaseOperation = operationId
	end
	local record, err = self:_update(profile, function(raw)
		return Data.save(
			raw,
			snapshot,
			profile.owner,
			self.runtime.now(),
			self.config.LeaseSeconds,
			release,
			operationId
		)
	end, deadline)
	profile.busy = false
	if not record then
		profile.suspended = true
		profile.state = if err == "SessionLost" then "SessionLost" else "SaveError"
		profile.error = err
		return false, err
	end
	profile.savedRevision = revision
	profile.suspended = false
	profile.expires = if record.Session then record.Session.ExpiresAt else 0
	profile.state = if release then "Closed" elseif profile.revision == revision then "Saved" else "Pending"
	profile.error = nil
	return true
end

return Store
