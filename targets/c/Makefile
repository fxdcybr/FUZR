CC=gcc
CFLAGS=-Wall -Wextra -g -O0 -fno-stack-protector -no-pie

all: vulnerable fixed

vulnerable: vulnerable.c
	$(CC) $(CFLAGS) -o vulnerable vulnerable.c

fixed: fixed.c
	$(CC) -Wall -Wextra -g -O0 -o fixed fixed.c

clean:
	rm -f vulnerable fixed

.PHONY: all clean
