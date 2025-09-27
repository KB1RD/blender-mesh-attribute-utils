out = mesh_attribute_utils-0.2.0.zip

$(out): src/*.py
	blender --command extension build --source-dir src --verbose

.PHONY: install test clean

install: $(out)
	blender --command extension install-file -r user_default --enable $(out)

test: install
	blender test.blend

clean:
	rm $(out)