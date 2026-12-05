
#include <stdio.h>
#include <string.h>

#ifdef _WIN32
#include <windows.h>
#else
#include <stdlib.h>
#endif

int main(void)
{
    char input[128];

    if (fgets(input, sizeof(input), stdin) == NULL)
    {
        return 1;
    }

    input[strcspn(input, "\n")] = '\0';

    if (strcmp(input, "TRIGGER_CRASH") == 0)
    {
        fprintf(stderr, "[!] Intentional crash triggered.\n");

#ifdef _WIN32
        ExitProcess((UINT)0xC0000005);
#else
        abort();
#endif
    }

    printf("[+] Program completed normally.\n");
    return 0;
}
