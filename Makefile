

SVGS := $(wildcard svg.d/*.svg)

all:
	echo ${SVGS}


work.d/test:
	touch work.d/test

work.d/%.svg : svg.d/%.svg
	$(CC) $(CFLAGS) -c $*.c

#all:
#	for arg in *.svg; do echo $${arg}; done
