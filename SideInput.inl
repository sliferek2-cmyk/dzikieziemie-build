    // Win64 input replay. Leave avatar visibility, poses, damage and collisions to the game.
    if(FParse::Param(FCommandLine::Get(),TEXT("BowCamera"))){
        const int32 F=++DuelFrame;
        int32 Take=0;
        FParse::Value(FCommandLine::Get(),TEXT("BowTier="),Take);
        using KitItem=SurvivalInventory::Item;
        constexpr KitItem Kits[]={KitItem::LilyBow,KitItem::WoodenSword,KitItem::BattleAxe,KitItem::StoneAxe,
            KitItem::StoneSpear,KitItem::StoneMace,KitItem::Fists,KitItem::WarChain};
        if(Take<0 || Take>=8){FPlatformMisc::RequestExit(false);return;}
        const auto Wanted=Kits[Take];
        auto Press=[&](FKey Button,bool Down){
            PC->InputKey(FInputKeyEventArgs(nullptr,INPUTDEVICEID_NONE,Button,Down?IE_Pressed:IE_Released,Down?1.f:0.f,false,0));
        };
        auto ClickKey=[&](FKey Button){Press(Button,true);Press(Button,false);};
        if(F==8) ClickKey(EKeys::Enter);
        if(F==31 && Take!=6){
            const int32 Dest=Take==3?8:Take==0?11:6;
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
        if(F==35)ClickKey(Take==0?EKeys::Eight:Take==3?EKeys::Five:Take==6?EKeys::Zero:EKeys::Seven);
        if(Take && F==36)ClickKey(EKeys::Y);
        if((Take==1 || Take==2 || Take==5 || Take==7) && F==37)ClickKey(EKeys::Y);
        if(Take && F==40)ClickKey(EKeys::L);
        const bool BuiltIn=Take>0 && Take!=2;
        if(F==41){
            if(BuiltIn){Press(EKeys::LeftShift,true);Press(EKeys::F10,true);}
            else{
                TourEye=GetWorld()->SpawnActor<ACameraActor>();
                if(TourEye.IsValid()){
                    TourEye->GetCameraComponent()->SetFieldOfView(56.f);
                    PC->SetViewTarget(TourEye.Get());
                }
            }
        }
        if(BuiltIn && F==44){Press(EKeys::F10,false);Press(EKeys::LeftShift,false);}
        if(F==48 && DuelTarget.IsValid()){
            const auto EnemyPos=DuelTarget->GetActorLocation();
            GetCharacterMovement()->StopMovementImmediately();
            SetActorLocation(FVector(EnemyPos.X-312.,EnemyPos.Y,GetActorLocation().Z+8.),false,nullptr,ETeleportType::TeleportPhysics);
        }
        if(F>=42 && !Take){
            const auto Mark=Valley->ValleyOrigin+FVector(20550.,0.,DzValley::SurfaceZ(20550.,0.));
            if(F<149)PC->SetControlRotation((Mark+FVector(0,0,7.)-GetPawnViewLocation()).Rotation());
            if(F==57)Press(EKeys::LeftMouseButton,true);
            if(F==137)Press(EKeys::LeftMouseButton,false);
            if(F>174 && F<290 && (Mark-GetActorLocation()).Size2D()>143.)AddMovementInput(FVector(1,0,0),.78f);
            if(F==300)ClickKey(EKeys::E);
        }
        if(Take && F>=50 && DuelTarget.IsValid()){
            const auto Delta=DuelTarget->GetActorLocation()-GetActorLocation();
            PC->SetControlRotation(Delta.GetSafeNormal2D().Rotation());
            const double TargetRange=Take==4 || Take==7?217.:Take==6?114.:Take==3?136.:160.;
            if(Delta.Size2D()>TargetRange+13.)AddMovementInput(Delta.GetSafeNormal2D(),.55f);
            if(Delta.Size2D()<TargetRange-16.)AddMovementInput(-Delta.GetSafeNormal2D(),Take==6?.3f:.42f);
            if(F>=64 && F<360 && Attack.Mode==DzCombat::Phase::Idle && F%4==0)ClickKey(EKeys::LeftMouseButton);
        }
        if(TourEye.IsValid()){
            const auto Focus=GetActorLocation()+FVector(Take?96.:74.,0.,Take?25.:3.);
            const double Arc=FMath::Clamp((F-42.)/330.,0.,1.);
            const auto Eye=Focus+FVector((Take==3 || Take==5?112.:-108.)+Arc*95.,Take?605.:460.,Take?83.:45.);
            TourEye->SetActorLocationAndRotation(Eye,(Focus-Eye).Rotation());
        }
        const int32 ChangeView=Take==6?166:365;
        if(F==ChangeView){
            if(BuiltIn)Press(EKeys::F10,true);
            else PC->SetViewTarget(this);
        }
        if(F==ChangeView+3 && BuiltIn)Press(EKeys::F10,false);
        if(F==56 || F==89 || F==115 || F==155 || F==202 || F==255 || F==315 || F==352 || F==389){
            UE_LOG(LogTemp,Display,TEXT("SideQA t=%d f=%d eq=%d side=%d body=%d hidden=%d hp=%.1f gap=%.0f phase=%d pins=%d ammo=%d"),Take,F,
                int(CombatWeapon()==Wanted),int(SideView),int(Figure && Figure->IsVisible()),int(ToolRoot->bHiddenInGame),
                DuelTarget.IsValid()?DuelTarget->Brain.Health:0.f,DuelTarget.IsValid()?GetDistanceTo(DuelTarget.Get()):0.f,
                int(Attack.Mode),WorldPins.Num(),Inventory->CountItem(ESurvivalItem::Branch));
        }
        if(F==89 || F==115 || F==155 || F==202 || F==255){
            UE_LOG(LogTemp,Display,TEXT("SideLens t=%d f=%d distance=%.0f hands=%d"),Take,F,
                FVector::Dist(PC->PlayerCameraManager->GetCameraLocation(),GetActorLocation()),
                int(LeftFist->IsVisible())+int(GripHand->IsVisible()));
        }
        if(F>=42 && F<402 && F%3==0){
            const auto Path=FPaths::ProjectSavedDir()/FString::Printf(TEXT("Archery-%d-%04d.png"),Take,F);
            FScreenshotRequest::RequestScreenshot(Path,false,false);
        }
        if(F==420)FPlatformMisc::RequestExit(false);
        return;
    }
