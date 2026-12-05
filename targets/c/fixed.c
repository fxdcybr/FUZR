
#include <stdio.h>
#include <string.h>

int main(void)
{
    char username[16];
    char input[1024];

    printf("Enter username: ");
    fflush(stdout);

    if (fgets(input, sizeof(input), stdin) == NULL)
    {
        fprintf(stderr, "[-] Failed to read input.\n");
        return 1;
    }

    input[strcspn(input, "\n")] = '\0';

    size_t input_length = strlen(input);

    if (input_length >= sizeof(username))
    {
        printf("[-] Input rejected: username is too long.\n");
        return 0;
    }

    memcpy(username, input, input_length + 1);

    printf("[+] Welcome, %s!\n", username);

    return 0;
}
