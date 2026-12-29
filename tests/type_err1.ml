if 1 < 2 then 42 else true
# expect ast: (if (< 1 2) 42 true)
# expect check: TYPE ERROR: if branches must have same type, got int and bool
