#include <lookup.hpp>
#include <fstream>
#include <iostream>

int main(int argc,char **argv) {
    using namespace dupre::ending;
    if (argc != 2) return 1;
    std::ifstream input(argv[1],std::ios::binary);
    if (!input) return 1;
    for (Key i=0;i<count;++i) {
        Value expected{};
        if (!input.read(reinterpret_cast<char*>(&expected),1) || expected!=lookup(i)) {
            std::cerr << "Wrong compact entry " << i << '\n';
            return 1;
        }
    }
    if (input.peek()!=EOF || lookup(count)!=invalid || lookup(Key(-1))!=invalid) return 1;
    std::cout << count << " " << sizeof(dupre::ending::data) << '\n';
}
