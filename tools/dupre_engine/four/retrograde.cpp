// Diagnostic solver. No table or special case is connected to the player.
// A layer contains the reversible moves for a fixed arrangement of pawns.
// Captures, promotions and pushes leave it for an already solved layer.
#include "index.hpp"
#include "resolve.hpp"
#include <algorithm>
#include <array>
#include <fstream>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <string>
#include <vector>

namespace dupre::four {
namespace {
using Table = std::vector<Value>;
constexpr IdSupply ids{5,5,4,0};
Table three;
std::array<Table,groups> results;

void check(bool ok,const char *why) {
    if (!ok) throw std::logic_error(why);
}

Table read(const std::string &file,Key size) {
    Table data(size);
    std::ifstream f(file,std::ios::binary);
    check(f.read(reinterpret_cast<char *>(data.data()),size).good() && f.peek()==EOF,"Missing or truncated table");
    return data;
}

void add(Board &b,int cell,Type type,Side side) {
    Piece &p=b.pieces[b.count];
    p.id=++b.count;
    p.type=type;
    p.side=side;
    p.at=cell;
    p.moved=true;
    p.hp=p.max_hp=p.power=1;
    b.cells[cell]=b.count;
}

bool decode(Family family,Key k,Board &b,bool reverse=false) {
    const int band=k/strip;
    int a=k/128%64,d=k/2%64,x=band%64,y;
    if (family.race()) {
        x=(1+band/(48*4))*8+band/48%4;
        y=(6-band%48/8)*8+band%8;
    } else if (family.pawn()) {
        y=(6-band/(64*4))*8+band/64%4;
    } else {
        int c=band/64,r=0;
        while (c>r) c-=++r;
        y=8*r+c;
    }
    if (a==d || a==x || a==y || d==x || d==y || x==y) return false;
    const auto [left,right]=family.extras();
    const int flip=reverse ? 56 : 0;
    const Side own=reverse ? Side::black : Side::white;
    const Side enemy=reverse ? Side::white : Side::black;
    b.actor=k%2 ? enemy : own;
    b.turn=1;
    b.next_id=ids.first;
    add(b,a^flip,Type::classic,own);
    add(b,d^flip,Type::classic,enemy);
    add(b,x^flip,left,own);
    add(b,y^flip,right,enemy);
    return true;
}

struct Counts {
    std::uint64_t states{},edges{},wins{},trades{},promotions{},quiet{};
    bool operator==(const Counts &r) const {
        return states==r.states && edges==r.edges && wins==r.wins && trades==r.trades &&
               promotions==r.promotions && quiet==r.quiet;
    }
    void print() const {
        std::cout << states << " " << edges << " " << wins << " " << trades << " "
                  << promotions << " " << quiet << std::endl;
    }
};

// During construction, only a quiet non-promoting move needs no resolver.
// The complete forward pass checks this shortcut on every legal edge.
Index quiet(Board &b,Action a) {
    const Byte slot=b.cells[a.from];
    Piece &p=b.pieces[slot-1];
    std::swap(b.cells[a.from],b.cells[a.to]);
    p.at=a.to;
    b.actor=a.side==Side::white ? Side::black : Side::white;
    const auto child=locate(b);
    b.actor=a.side;
    p.at=a.from;
    std::swap(b.cells[a.from],b.cells[a.to]);
    return child;
}

template<bool strict,class Edge>
void actions(Board &b,Actions &legal,Counts &work,Edge emit) {
    ++work.states;
    legal.clear();
    generate(b,legal);
    check(!legal.empty(),"Unexpected forced pass");
    auto finish=[&](const Step &s,Index expected,bool promotion) {
        check(s.status==Status::completed,"Action was not completed");
        const Board &next=s.state;
        ++work.edges;
        if (promotion) ++work.promotions;
        if (expected.family>=0) {
            const Index actual=locate(next);
            check(actual.family==expected.family && actual.key==expected.key,"Quiet move changed state");
        }
        if (next.result!=Result::ongoing) {
            check(next.result==(b.actor==Side::white ? Result::white : Result::black),"Bad terminal");
            ++work.wins;
            emit(Index{},-1); // captured the opposing king
            return;
        }
        check(next.actor!=b.actor,"Retained turn");
        if (next.count==3) {
            const Key k=ending::index(next);
            check(k<three.size() && three[k]!=invalid,"Invalid trade");
            ++work.trades;
            emit(Index{},k);
        } else {
            const Index i=locate(next);
            check(i.family>=0,"Outside four-piece domain");
            emit(i,0);
        }
    };
    for (const Action a:legal) {
        const Piece *p=b.at(a.from);
        check(p && p->id==a.id && a.side==b.actor && a.kind==Kind::move,"Unexpected action");
        Index expected;
        if (!b.at(a.to) && !(p->type==Type::pawn && (row(a.to)==0 || row(a.to)==7))) {
            check(!en_passant(b,*p,a.to),"Unexpected en passant");
            ++work.quiet;
            expected=quiet(b,a);
            check(expected.family>=0,"Invalid quiet successor");
            if (!strict) {
                ++work.edges;
                emit(expected,0);
                continue;
            }
        }
        const Step s=strict ? resolve(b,Command{a},ids) : detail::resolve_generated(b,a,ids);
        if (s.status==Status::pending) {
            check(s.state.choice.kind==Prompt::promotion && s.state.choice.owner==b.actor,"Unexpected prompt");
            for (Type t:promotions)
                finish(resolve(s.state,Command{{},Prompt::promotion,t},ids),{},true);
        } else finish(s,expected,false);
    }
}

int advance(int child) {
    check(child!=invalid && std::abs(child)<127,"Missing or out-of-range distance");
    return child==0 ? 0 : child<0 ? 1-child : -1-child;
}

int external(Index i,int capture) {
    if (i.family<0) return capture<0 ? 1 : advance(three[capture]);
    const auto &data=results.at(i.family);
    check(i.key<data.size(),"Missing family dependency");
    return advance(data[i.key]);
}

struct Layer {
    const Family f;
    const Key first,n;
    Table &data;
    std::vector<Byte> remaining,loss;
    std::vector<Key> offset;
    // External actions can start at very different distances. A simple
    // FIFO would sometimes lock in a slower win before a faster one.
    std::array<std::vector<Key>,128> buckets;
    Actions legal;

    Layer(Family family,Key start) :
        f(family),first(start),n(f.block()),data(results.at(f.id)),
        remaining(n),loss(n),offset(n+1) {}

    void schedule(Key parent,int v) {
        auto &old=data[first+parent];
        check(v && std::abs(v)<128 && old>=0,"Invalid distance update");
        if (old && (v<0 || old<=v)) return;
        old=v;
        buckets[std::abs(v)].push_back(parent);
    }

    template<bool collect>
    void traverse(Counts &work,std::vector<Key> &parents,std::vector<Key> &cursor) {
        for (Key k=0;k<n;++k) {
            Board b{};
            if (!decode(f,first+k,b)) continue;
            const auto self=locate(b);
            check(self.family==f.id && self.key==first+k,"Invalid key round trip");
            int win=128;
            actions<false>(b,legal,work,[&](Index i,int capture){
                if (i.family==f.id && i.key>=first) {
                    check(i.key<first+n,"Forward layer dependency");
                    const Key to=i.key-first;
                    if (collect) {
                        check(cursor[to]<offset[to+1],"Too many incoming links");
                        parents[cursor[to]++]=k;
                    } else {
                        ++offset[to+1];
                        check(++remaining[k]<64,"Too many moves");
                    }
                    return;
                }
                if (collect) return;
                const int v=external(i,capture);
                if (v>0) win=std::min(win,v);
                else if (v<0) loss[k]=std::max<int>(loss[k],-v);
                else check(++remaining[k]<64,"Too many holds");
            });
            if (!collect) {
                data[first+k]=0;
                if (win<128) schedule(k,win);
                else if (!remaining[k]) schedule(k,-loss[k]);
            }
        }
    }

    void solve(Counts &one,Counts &two) {
        std::vector<Key> parents,cursor;
        traverse<false>(one,parents,cursor);
        std::partial_sum(offset.begin(),offset.end(),offset.begin());
        parents.resize(offset.back());
        cursor=offset;
        traverse<true>(two,parents,cursor);
        check(one==two,"Traversal mismatch");
        for (Key i=0;i<n;++i) check(cursor[i]==offset[i+1],"Incoming links lost");
        for (int d=1;d<128;++d) {
            for (Key child:buckets[d]) {
                const int v=data[first+child];
                if (std::abs(v)!=d) continue; // improved before this bucket
                for (Key j=offset[child];j<offset[child+1];++j) {
                    const Key k=parents[j];
                    if (v<0) schedule(k,d+1);
                    else if (!data[first+k]) {
                        check(remaining[k]>0,"Duplicate losing edge");
                        loss[k]=std::max<int>(loss[k],d+1);
                        if (!--remaining[k]) schedule(k,-loss[k]);
                    }
                }
            }
        }
    }
};

Counts review(Family f,bool reverse) {
    const Table &data=results[f.id];
    Counts work{};
    Actions legal;
    for (Key k=0;k<f.size();++k) {
        Board b{};
        if (!decode(f,k,b,reverse)) {
            check(data[k]==invalid,"Occupied square stored");
            continue;
        }
        const auto self=locate(b);
        check(self.family==f.id && self.key<data.size() && data[k]!=invalid &&
              data[k]==data[self.key],"Orientation mismatch");
        int win=128,loss=0;
        bool hold=false;
        actions<true>(b,legal,work,[&](Index i,int capture) {
            const int v=external(i,capture);
            if (v>0) win=std::min(win,v);
            else if (!v) hold=true;
            else loss=std::max(loss,-v);
        });
        check(data[k]==(win<128 ? win : hold ? 0 : -loss),"Outcome or distance disagrees");
    }
    return work;
}

void solve(int id,const std::string &dir) {
    const Family f{id};
    auto &data=results[id];
    data.assign(f.size(),invalid);
    Counts work{},again{};
    for (Key layer=0;layer<f.layers();++layer)
        Layer(f,layer*f.block()).solve(work,again);
    std::cout << "solved ";
    work.print();
    for (bool reverse:{false,true}) {
        const Counts checked=review(f,reverse);
        check(checked==work,"Different move counts in forward checks");
        std::cout << (reverse ? "reversed " : "verified ");
        checked.print();
    }
    std::ofstream out(dir+"/"+names[id]+".bin",std::ios::binary);
    out.write(reinterpret_cast<const char *>(data.data()),data.size());
    out.close();
    check(out.good(),"Could not save solution");
}
} // namespace
} // namespace dupre::four

int main(int argc,char **argv) {
    using namespace dupre::four;
    try {
        check(argc==4,"Expected family, three-piece solution and output directory");
        const std::string name=argv[1],dir=argv[3];
        int id=0;
        while (id<groups && names[id]!=name) ++id;
        check(id<groups,"Unknown family");
        three=read(argv[2],dupre::ending::count);
        if (id>=10) {
            // A promoted pawn may be any non-pawn. If both sides have
            // pawns left, a promotion leads to four possible pawn families.
            for (int prior=0;prior<id;++prior) {
                if (id==14 && prior<10) continue;
                if (id<14 && prior>=10) continue;
                results[prior]=read(dir+"/"+names[prior]+".bin",Family{prior}.size());
            }
        }
        solve(id,dir);
    } catch (const std::exception &e) {
        std::cerr << e.what() << std::endl;
        return 1;
    }
}
