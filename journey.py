"""In-memory session observations. Live wallet data stays out of logs."""
class Journey:
    def __init__(self):
        from suit import Suit
        self.suit=Suit();self.wallet_start=None
        self.started=None;self.initial=None;self.balance=None;self.last=None
    def sample(self,frame,now):
        if frame.game.state!=3 or not frame.actor.HasField('state'):
            self.__init__();return
        if self.started is None or now-self.last>6:
            self.__init__();self.started=now
        self.suit.sample(frame,now)
        self.last=now
        self.balance=int(frame.actor.state.uec_balance)
    def view(self,show):
        if not show:self.initial=None
        if self.started is None:return {}
        out={'seconds':int(self.last-self.started),'suit':self.suit.view()}
        if show:
            if self.initial is None:self.initial=self.balance;self.wallet_start=self.last
            out["walletSeconds"]=int(self.last-self.wallet_start)
            out.update(balance=str(self.balance),net=str(self.balance-self.initial))
        return out
