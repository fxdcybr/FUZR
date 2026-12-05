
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

    printf("[*] Processing username...\n");

    /* INTENTIONALLY VULNERABLE:
       strcpy does not check the destination buffer size.
       Input longer than 15 characters can overflow username.
    */
    strcpy(username, input);

    printf("[+] Welcome, %s!\n", username);

    return 0;
}
