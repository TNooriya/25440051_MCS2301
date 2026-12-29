let fun inc(x) = x + 1 in inc(true)
# expect ast: (fun inc x (+ x 1) (call inc true))
# expect check: TYPE ERROR: function 'inc' expects int argument, got bool