-- Reserve the header and save status before allocating space to the preview.
return function(height)
	local top, bottom = 68, 60
	local available = math.max(0, height - top - bottom)
	local card = if available >= 206 then math.min(124, available - 100) else 0
	local previewSpace = if card > 0 then card + 8 else 0
	return card, top + previewSpace, available - previewSpace
end
