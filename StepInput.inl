    // Win64 input replay. Leave avatar visibility, poses, damage and collisions to the game.
    if(FParse::Param(FCommandLine::Get(),TEXT("BowCamera"))){
        const int32 F=++DuelFrame;
        int32 Take=0;
        FParse::Value(FCommandLine::Get(),TEXT("BowTier="),Take);
        using KitItem=SurvivalInventory::Item;
        constexpr KitItem Kits[]={KitItem::WoodenSword,KitItem::WoodenSword,KitItem::BattleAxe,KitItem::StoneAxe,
            KitItem::StoneSpear,KitItem::StoneMace,KitItem::Fists,KitItem::WarChain};
        if(Take<0 || Take>=8){FPlatformMisc::RequestExit(false);return;}
        const auto Wanted=Kits[Take];
        auto Press=[&](FKey Button,bool Down){
            PC->InputKey(FInputKeyEventArgs(nullptr,INPUTDEVICEID_NONE,Button,Down?IE_Pressed:IE_Released,Down?1.f:0.f,false,0));
        };
        auto ClickKey=[&](FKey Button){Press(Button,true);Press(Button,false);};
        if(F==8) ClickKey(EKeys::Enter);
        if(F==31 && Take!=6){
            const int32 Dest=Take==3?8:6;
            if(KitItem(Inventory->GetWorn(Dest))!=Wanted){
                if(!Inventory->CountItem(ESurvivalItem(Wanted))){
                    for(int32 I=0;I<SurvivalInventory::Slots;++I)
                        if(Inventory->GetSlot(I).Type==KitItem::WoodenClub){Inventory->RemoveItem(I,1);break;}
                    Inventory->AddItem(ESurvivalItem(Wanted),1);
                }
                for(int32 I=0;I<SurvivalInventory::Slots;++I)
                    if(Inventory->GetSlot(I).Type==Wanted){Inventory->EquipTo(I,Dest);break;}
            }
        }
        if(F==35)ClickKey(Take==3?EKeys::Five:Take==6?EKeys::Zero:EKeys::Seven);
        if(F==36)ClickKey(EKeys::Y);
        if((Take==1 || Take==2 || Take==5 || Take==7) && F==37)ClickKey(EKeys::Y);
        if(F==40)ClickKey(EKeys::L);

        if(F==41){Press(EKeys::LeftShift,true);Press(EKeys::F10,true);}
        if(F==44){Press(EKeys::F10,false);Press(EKeys::LeftShift,false);}
        if(F==48 && DuelTarget.IsValid()){
            const auto EnemyPos=DuelTarget->GetActorLocation();
            GetCharacterMovement()->StopMovementImmediately();
            SetActorLocation(FVector(EnemyPos.X-365.,EnemyPos.Y,GetActorLocation().Z+8.),false,nullptr,ETeleportType::TeleportPhysics);
        }
        const FKey AimKey[]={EKeys::NumPadSeven,EKeys::NumPadNine,EKeys::Down,EKeys::Left,
                               EKeys::NumPadThree,EKeys::Right,EKeys::Up,EKeys::NumPadOne};
        if(F==55)Press(AimKey[Take],true);
        if(F==56 && Take%2==0)Press(EKeys::LeftShift,true);
        if(F==58 && Take%2==0)Press(EKeys::W,true);
        if(F==63)ClickKey(EKeys::LeftMouseButton);
        if(F==68 && Take%2==0){Press(EKeys::W,false);Press(EKeys::LeftShift,false);}
        if(F==120 || F==127)Press(EKeys::D,true);
        if(F==122 || F==132)Press(EKeys::D,false);
        if(F>=50 && DuelTarget.IsValid()){
            const auto Delta=DuelTarget->GetActorLocation()-GetActorLocation();
            PC->SetControlRotation(Delta.GetSafeNormal2D().Rotation());
            if(F>=154 && Delta.Size2D()>140.)AddMovementInput(Delta.GetSafeNormal2D(),.55f);
            if(F==162)ClickKey(EKeys::LeftMouseButton);
        }
        if(F==69 || F==95 || F==135 || F==172 || F==205){
            UE_LOG(LogTemp,Display,TEXT("StepQA take=%d frame=%d dir=%d,%d step=%d dodge=%d phase=%d hp=%.0f"),Take,F,
                StrikeAim.side,StrikeAim.up,int(AttackStep.active),int(Evasion.remaining>0),int(Attack.Mode),
                DuelTarget.IsValid()?DuelTarget->Brain.Health:0.f);
        }
        if(F>=51 && F<231 && F%3==0){
            const auto Path=FPaths::ProjectSavedDir()/FString::Printf(TEXT("Archery-%d-%04d.png"),Take,F);
            FScreenshotRequest::RequestScreenshot(Path,false,false);
        }
        if(F==245)FPlatformMisc::RequestExit(false);
        return;
    }
