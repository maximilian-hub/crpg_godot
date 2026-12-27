// Offline proof of outcomes on both sides of the observed disagreements.
// Bit zero of a key denotes Black to act. A cell is the actor's result.
// No promotion retaining four pieces is assumed to be a win or a draw.
#include "classic.hpp"
#include "resolve.hpp"
#include <algorithm>
#include <array>
#include <fstream>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <vector>

namespace dupre::ending {
namespace {
constexpr IdSupply ids{5,5,4,0};
using Table = std::vector<Value>;
using Pair = std::array<int,2>;
constexpr int stride=64*strip;
Table rook_against_bishop;

void require(bool ok) {
    if (!ok) throw std::logic_error("Invalid exchange graph");
}

void add(Board &b,int at,Type kind,Side side) {
    Piece &p=b.pieces[b.count];
    p.id=++b.count;
    p.type=kind;
    p.at=at;
    p.side=side;
    p.moved=true;
    p.hp=p.max_hp=p.power=1;
    b.cells[at]=b.count;
}

// No opposing pawns can stand side by side here. Any sideways movement
// is a capture, and the table below takes over immediately.
struct Family {
    Type own;
    Key size() const {
        return own==Type::pawn ? 6*6*strip : (own==Type::rook ? 10 : 4)*stride;
    }
    bool decode(Key k,Board &b) const {
        const int a=k/128%64,d=k/2%64;
        int x=(k/strip)%64,y;
        if (own==Type::pawn) {
            x=12+(k/strip%6)*8;
            y=12+(k/strip/6)*8;
        } else if (own==Type::rook) {
            // One octant for the bishop. Diagonal fixed points can
            // duplicate a position but have identical continuations.
            int band=k/stride,r=0;
            while (band>r) band-=++r;
            y=r*8+band;
        } else y=28+k/stride*8;
        if (a==d || a==x || a==y || d==x || d==y || x==y) return false;
        b.actor=(k&1) ? Side::black : Side::white;
        b.turn=1;
        b.next_id=ids.first;
        add(b,a,Type::classic,Side::white);
        add(b,d,Type::classic,Side::black);
        add(b,x,own,Side::white);
        add(b,y,own==Type::rook ? Type::bishop : Type::pawn,Side::black);
        return true;
    }
    Key index(int a,int d,int x,int y,Side actor) const {
        int band;
        if (own==Type::rook) {
            int r=y/8,c=y%8;
            if (r>3) { r=7-r; a^=56; d^=56; x^=56; }
            if (c>3) { c=7-c; a^=7; d^=7; x^=7; }
            auto transpose=[](int t) { return t%8*8+t/8; };
            if (r<c) {
                std::swap(r,c);
                a=transpose(a); d=transpose(d); x=transpose(x);
            }
            band=(r*(r+1)/2+c)*64+x;
        } else if (own==Type::pawn) {
            require(x%8==4 && y%8==4 && x>=12 && y>=12 && x<=52 && y<=52);
            band=(y/8-1)*6+x/8-1;
        } else {
            require(y%8==4 && y>=28 && y<=52);
            band=(y/8-3)*64+x;
        }
        const Key k=band*strip+(64*a+d)*2+(actor==Side::black);
        require(k<size());
        return k;
    }
    Key index(const Board &b) const {
        require(b.count==4 && b.pieces[0].type==Type::classic && b.pieces[1].type==Type::classic);
        require(b.pieces[2].type==own && b.pieces[3].type==(own==Type::rook ? Type::bishop : Type::pawn));
        return index(b.pieces[0].at,b.pieces[1].at,b.pieces[2].at,b.pieces[3].at,b.actor);
    }
};

struct Work {
    std::int64_t edges{},captures{},terminals{},promotions{},states{};
    bool operator==(const Work &r) const {
        return states==r.states && edges==r.edges && captures==r.captures &&
               terminals==r.terminals && promotions==r.promotions;
    }
};

template<bool checked, class Link, class Answer>
Work edges(Family f,const Table &three,Link link,Answer answer) {
    Work work{};
    Actions actions;
    for (Key k=0;k<f.size();++k) {
        Board b{};
        if (!f.decode(k,b)) continue;
        ++work.states;
        require(f.index(b)==k);
        actions.clear();
        generate(b,actions);
        require(!actions.empty() && actions.size()<64);
        const auto finish=[&](const Step &s,bool promotion) {
            require(s.status==Status::completed);
            const Board &next=s.state;
            ++work.edges;
            if (next.result!=Result::ongoing) {
                require(next.result==(b.actor==Side::white ? Result::white : Result::black));
                ++work.terminals;
                answer(k,Pair{1,1});
                return;
            }
            require(next.actor!=b.actor);
            if (next.count==3) {
                const auto at=index(next);
                require(at<count && three[at]!=invalid);
                const int v=(three[at]<0)-(three[at]>0);
                ++work.captures;
                answer(k,Pair{v,v});
            } else if (promotion) {
                require(next.count==4);
                ++work.promotions;
                if (!rook_against_bishop.empty() && next.pieces[3].type==Type::rook) {
                    // Black just promoted. Reorient the game from the
                    // rook's side. Its opponent acts first in this child.
                    require(f.own==Type::bishop && b.actor==Side::black &&
                            next.pieces[2].type==Type::bishop &&
                            next.pieces[3].side==Side::black && next.pieces[1].moved);
                    const Key ref=Family{Type::rook}.index(next.pieces[1].at,next.pieces[0].at,
                        next.pieces[3].at,next.pieces[2].at,Side::black);
                    const int v=-rook_against_bishop[ref];
                    require(v>=-1 && v<=1);
                    answer(k,Pair{v,v});
                    return;
                }
                const int lo=b.actor==Side::white ? -1 : 1;
                answer(k,Pair{lo,-lo});
            } else link(k,f.index(next));
        };
        for (const auto &a:actions) {
            const Step s=checked ? resolve(b,Command{a},ids) : detail::resolve_generated(b,a,ids);
            if (s.status!=Status::pending) finish(s,false);
            else {
                require(s.state.choice.kind==Prompt::promotion && s.state.choice.owner==b.actor);
                for (Type t:promotions)
                    finish(resolve(s.state,Command{{},Prompt::promotion,t},ids),true);
            }
        }
    }
    return work;
}

// Keep two counts of actions not yet proven losing, one per boundary.
// Fixed holds contribute permanently. A win for either actor propagates
// only after exhausting the other actor's alternatives at its parent.
struct Bound {
    Table value;
    std::vector<Byte> left;
    explicit Bound(Key n) : value(n,invalid),left(n) {}
    void option(Key k,int v) {
        if (value[k]==invalid) value[k]=0;
        if (v>0) value[k]=1;
        if (v>=0) require(++left[k]<96);
    }
    void propagate(const std::vector<Key> &offset,const std::vector<Key> &parents) {
        std::vector<Key> todo;
        for (Key k=0;k<value.size();++k) {
            if (value[k]==invalid) continue;
            if (!left[k]) value[k]=-1;
            if (value[k]) todo.push_back(k);
        }
        for (std::size_t i=0;i<todo.size();++i) {
            const Key child=todo[i];
            for (Key p=offset[child];p<offset[child+1];++p) {
                const Key k=parents[p];
                if (value[k]) continue;
                if (value[child]<0) value[k]=1;
                else if (--left[k]==0) value[k]=-1;
                else continue;
                todo.push_back(k);
            }
        }
    }
};

void solve(Family f,const Table &three,const std::string &path) {
    Bound lo(f.size()),hi(f.size());
    std::vector<Key> offset(f.size()+1);
    auto option=[&](Key k,Pair v) { lo.option(k,v[0]); hi.option(k,v[1]); };
    const auto work=edges<false>(f,three,[&](Key k,Key child) {
        ++offset[child+1];
        option(k,{0,0});
    },option);
    std::partial_sum(offset.begin(),offset.end(),offset.begin());
    require(work.edges==offset.back()+work.captures+work.terminals+work.promotions);
    std::vector<Key> parents(offset.back());
    auto cursor=offset;
    require(work==edges<false>(f,three,[&](Key k,Key child) {
        require(cursor[child]<offset[child+1]);
        parents[cursor[child]++]=k;
    },[](Key,Pair){}));
    for (Key k=0;k<f.size();++k) require(cursor[k]==offset[k+1]);
    lo.propagate(offset,parents);
    hi.propagate(offset,parents);
    // A separate pass through the checked submission path validates every
    // node, including holds, without using the predecessor list.
    Table v(f.size(),invalid),w(f.size(),invalid);
    auto choose=[&](Key k,Pair p) {
        v[k]=std::max<int>(v[k],p[0]);
        w[k]=std::max<int>(w[k],p[1]);
    };
    require(work==edges<true>(f,three,[&](Key k,Key child) {
        require(lo.value[child]!=invalid && hi.value[child]!=invalid);
        choose(k,{-lo.value[child],-hi.value[child]});
    },choose));
    require(v==lo.value && w==hi.value);
    int unknown=0;
    for (Key k=0;k<f.size();++k) if (v[k]!=invalid) {
        require((k&1) ? v[k]>=w[k] : v[k]<=w[k]);
        unknown+=v[k]!=w[k];
    }
    std::ofstream file(path,std::ios::binary);
    for (const auto *t : {&v,&w}) file.write(reinterpret_cast<const char *>(t->data()),t->size());
    file.close();
    require(file.good());
    std::cout<<work.states<<' '<<work.edges<<' '<<work.terminals<<' '
             <<work.captures<<' '<<work.promotions<<' '<<unknown<<std::endl;
}
}
}

int main(int argc,char **argv) {
    using namespace dupre;
    using namespace dupre::ending;
    require(argc==4 || argc==5);
    Table values(count);
    std::ifstream file(argv[1],std::ios::binary);
    file.read(reinterpret_cast<char *>(values.data()),count);
    require(file.good() && file.peek()==std::char_traits<char>::eof());
    const int i=std::stoi(argv[2]);
    require(i>=0 && i<4);
    if (argc==5) {
        require(i==0);
        const auto n=Family{Type::rook}.size();
        std::ifstream from(argv[4],std::ios::binary);
        rook_against_bishop.resize(n);
        Table repeat(n);
        from.read(reinterpret_cast<char *>(rook_against_bishop.data()),n);
        from.read(reinterpret_cast<char *>(repeat.data()),n);
        require(from.good() && from.peek()==std::char_traits<char>::eof());
        require(rook_against_bishop==repeat);
    }
    const Type t[]={Type::bishop,Type::knight,Type::pawn,Type::rook};
    solve({t[i]},values,argv[3]);
}
